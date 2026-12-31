# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The HTTP side of the gateway: Web Control, the public questions and the owner's private pages.

Who may do what:
  anyone who reaches the gateway   read Web Control, GET /api/state, POST /api/ask. Never a quantity.
  the shop's computer itself only  the owner's sign-in and every /api/owner/ request, and the optional voice.
The gateway listens on 127.0.0.1 unless the owner starts it with --lan. Even then the owner's pages answer only
to the computer the gateway runs on, because the local network is not encrypted.
"""
from __future__ import annotations

import base64
import binascii
import ipaddress
import json
import mimetypes
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__
from .auth import Locked, OwnerAuth, Refused
from .catalog import Catalog
from .config import Config
from .dialogue import Dialogue
from .importer import Importer, StockFileError
from .providers import VoiceProvider
from .providers.openai_voice import VoiceError
from .robot_link import RobotLink
from .text import language

MAX_BODY = 1_500_000
MAX_AUDIO = 1_000_000
VOICE_PER_HOUR = 60
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".png": "image/png", ".svg": "image/svg+xml", ".csv": "text/csv; charset=utf-8", ".webmanifest": "application/manifest+json"}
PAGE_POLICY = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"


class Gateway:
    """Everything one running gateway owns."""

    def __init__(self, config: Config, catalog: Catalog, auth: OwnerAuth, dialogue: Dialogue, importer: Importer, robot: RobotLink, voice: VoiceProvider | None = None, clock=time.monotonic):
        self.config, self.catalog, self.auth, self.dialogue, self.importer, self.robot, self.voice = config, catalog, auth, dialogue, importer, robot, voice
        self._clock = clock
        self._voice_uses: list[float] = []

    def public_state(self) -> dict:
        age = self.catalog.age_days()
        return {
            "source": "gateway", "version": __version__,
            "catalog": {"items": self.catalog.count(), "ageDays": None if age is None else round(age, 1), "stale": self.dialogue.is_stale()},
            "voice": {"enabled": self.voice is not None},
            "ownerPasswordSet": self.auth.has_password(),
            "robot": self.robot.state(),
        }

    @staticmethod
    def is_local(address: str) -> bool:
        """True for a request that comes from the computer the gateway runs on."""
        try:
            return ipaddress.ip_address(address).is_loopback
        except ValueError:
            return False

    def voice_allowed(self) -> bool:
        now = self._clock()
        self._voice_uses = [t for t in self._voice_uses if now - t < 3600]
        if len(self._voice_uses) >= VOICE_PER_HOUR:
            return False
        self._voice_uses.append(now)
        return True


def make_handler(gateway: Gateway):
    web_root = Path(gateway.config.web_root).resolve()

    class Handler(BaseHTTPRequestHandler):
        server_version = "AlBashirGateway/" + __version__
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):   # no request line, no question and no name is ever logged
            pass

        # ------------------------------------------------------------------------------------------ helpers
        def _local(self) -> bool:
            return gateway.is_local(self.client_address[0])

        def _host_ok(self) -> bool:
            """A page of another site that was pointed at this address by DNS is refused: the Host must be an address."""
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
            if host == "localhost":
                return True
            try:
                ipaddress.ip_address(host)
                return True
            except ValueError:
                return False

        def _send(self, code: int, body: bytes, content_type: str, page: bool = False) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-cache" if page else "no-store")
            if page:
                self.send_header("Content-Security-Policy", PAGE_POLICY)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, code: int, data) -> None:
            self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _body(self) -> dict | None:
            """A JSON object, or None after an error answer was sent. A form post from another site never gets here."""
            if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
                self._json(415, {"error": "json-only"})
                return None
            try:
                length = int(self.headers.get("Content-Length") or "0")
            except ValueError:
                length = -1
            if length < 0 or length > MAX_BODY:
                self._json(413, {"error": "too-large"})
                return None
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            except (ValueError, UnicodeDecodeError):
                self._json(400, {"error": "not-json"})
                return None
            if not isinstance(data, dict):
                self._json(400, {"error": "not-an-object"})
                return None
            return data

        def _owner(self) -> bool:
            if not self._local():
                self._json(403, {"error": "owner-pages-on-the-shop-computer-only"})
                return False
            if not gateway.auth.check(self.headers.get("X-Owner-Token")):
                self._json(401, {"error": "owner-login-required"})
                return False
            return True

        def _static(self, path: str) -> None:
            relative = path.lstrip("/") or "index.html"
            target = (web_root / relative).resolve()
            if web_root not in target.parents and target != web_root or not target.is_file():
                self._send(404, b"Not found.", "text/plain; charset=utf-8")
                return
            kind = TYPES.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            self._send(200, target.read_bytes(), kind, page=True)

        # ---------------------------------------------------------------------------------------------- GET
        def do_GET(self):   # noqa: N802
            if not self._host_ok():
                self._json(400, {"error": "host"})
                return
            path = self.path.split("?", 1)[0]
            if path == "/api/state":
                self._json(200, gateway.public_state())
            elif path == "/api/owner/stock":
                if self._owner():
                    self._json(200, {"rows": gateway.catalog.owner_rows(), "ageDays": gateway.catalog.age_days()})
            elif path == "/api/owner/alerts":
                if self._owner():
                    self._json(200, {"alerts": gateway.catalog.alerts()})
            elif path.startswith("/api/"):
                self._json(404, {"error": "unknown"})
            else:
                self._static(path)

        do_HEAD = do_GET   # noqa: N815

        # --------------------------------------------------------------------------------------------- POST
        def do_POST(self):   # noqa: N802
            if not self._host_ok():
                self._json(400, {"error": "host"})
                return
            path = self.path.split("?", 1)[0]
            data = self._body()
            if data is None:
                return
            if path == "/api/ask":
                self._ask(data)
            elif path == "/api/session/end":
                gateway.dialogue.forget(str(data.get("session") or "")[:64])
                self._json(200, {"ok": True})
            elif path == "/api/voice":
                self._voice(data)
            elif path == "/api/owner/login":
                self._login(data)
            elif path.startswith("/api/owner/"):
                if self._owner():
                    self._owner_post(path, data)
            else:
                self._json(404, {"error": "unknown"})

        def _ask(self, data: dict) -> None:
            text = data.get("text")
            if not isinstance(text, str) or len(text) > 400:
                self._json(400, {"error": "text"})
                return
            gateway.robot.cue("thinking")
            answer = gateway.dialogue.ask(text, language(data.get("lang")), str(data.get("session") or "")[:64])
            gateway.robot.cue("reply")
            self._json(200, answer)

        def _voice(self, data: dict) -> None:
            if not self._local():
                self._json(403, {"error": "voice-on-the-shop-computer-only"})
                return
            if gateway.voice is None:
                self._json(409, {"error": "voice-not-configured"})
                return
            try:
                audio = base64.b64decode(str(data.get("audio_base64") or ""), validate=True)
            except (binascii.Error, ValueError):
                audio = b""
            if not audio or len(audio) > MAX_AUDIO:
                self._json(400, {"error": "audio"})
                return
            if not gateway.voice_allowed():
                self._json(429, {"error": "voice-limit"})
                return
            try:   # The recording and its text live in this request only: nothing is written to disk or to a log.
                heard = gateway.voice.transcribe(audio, str(data.get("mime") or ""))
                gateway.robot.cue("thinking")
                answer = gateway.dialogue.ask(heard, language(data.get("lang")), str(data.get("session") or "")[:64])
                sound, kind = gateway.voice.speak(answer["reply"])
                gateway.robot.cue("reply")
            except VoiceError as error:
                self._json(502, {"error": "voice-provider", "detail": str(error)})
                return
            self._json(200, {**answer, "heard": heard, "audio_base64": base64.b64encode(sound).decode("ascii"), "audio_mime": kind})

        def _login(self, data: dict) -> None:
            if not self._local():
                self._json(403, {"error": "owner-pages-on-the-shop-computer-only"})
                return
            try:
                token = gateway.auth.login(str(data.get("password") or ""))
            except Locked:
                self._json(429, {"error": "locked", "retryAfterS": 60})
            except Refused:
                self._json(403, {"error": "refused"})
            else:
                self._json(200, {"token": token, "validForS": 900})

        def _owner_post(self, path: str, data: dict) -> None:
            catalog = gateway.catalog
            try:
                if path == "/api/owner/logout":
                    gateway.auth.logout(self.headers.get("X-Owner-Token"))
                    self._json(200, {"ok": True})
                elif path == "/api/owner/stock/adjust":
                    delta = data.get("delta")
                    if not isinstance(delta, int) or isinstance(delta, bool) or delta == 0 or abs(delta) > 1000:
                        self._json(400, {"error": "delta"})
                        return
                    self._json(200, catalog.adjust(str(data.get("sku") or ""), delta))
                elif path == "/api/owner/import/preview":
                    raw = base64.b64decode(str(data.get("data_base64") or ""), validate=True)
                    self._json(200, gateway.importer.preview(str(data.get("filename") or ""), raw))
                elif path == "/api/owner/import/commit":
                    self._json(200, gateway.importer.commit(str(data.get("import_id") or "")))
                elif path == "/api/owner/import/discard":
                    gateway.importer.discard(str(data.get("import_id") or ""))
                    self._json(200, {"ok": True})
                elif path == "/api/owner/import/rollback":
                    self._json(200, {"restored": catalog.rollback()})
                elif path == "/api/owner/alerts/ack":
                    self._json(200, {"acknowledged": catalog.acknowledge(data.get("id") if isinstance(data.get("id"), int) else None)})
                elif path == "/api/owner/alerts/clear":
                    self._json(200, {"removed": catalog.clear_alerts()})
                else:
                    self._json(404, {"error": "unknown"})
            except StockFileError as error:
                self._json(422, {"error": "stock-file", "code": error.code, "row": error.row})
            except (binascii.Error, ValueError):
                self._json(400, {"error": "not-valid"})
            except KeyError:
                self._json(404, {"error": "no-such-product"})

    return Handler


def make_server(gateway: Gateway, host: str | None = None, port: int | None = None) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host or gateway.config.host, gateway.config.port if port is None else port), make_handler(gateway))
    server.daemon_threads = True
    return server
