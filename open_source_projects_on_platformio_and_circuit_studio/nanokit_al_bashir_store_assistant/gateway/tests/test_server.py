# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The gateway over HTTP, on a port of this computer: what anyone gets, what only the signed-in owner gets, and what the robot is sent."""
from __future__ import annotations

import base64
import http.client
import json
import threading

import pytest
from conftest import DEMO, csv_bytes

from al_bashir_gateway.auth import OwnerAuth
from al_bashir_gateway.config import Config
from al_bashir_gateway.importer import Importer
from al_bashir_gateway.providers.openai_voice import OpenAIVoice, VoiceError
from al_bashir_gateway.robot_link import CUES, RobotLink
from al_bashir_gateway.server import Gateway, make_server

PASSWORD = "a long owner password"


class FakeResponse:
    def __init__(self, body: bytes = b"{}", status: int = 200):
        self._body, self.status = body, status

    def read(self, *_):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class RobotRecorder:
    """Stands where the robot would be and keeps every request the gateway makes to it."""

    def __init__(self):
        self.requests = []

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        return FakeResponse(json.dumps({"source": "device", "state": "idle"}).encode())

    def cues(self):
        return [r.data.decode() for r in self.requests if r.full_url.endswith("/api/cue")]


class FakeVoice:
    def __init__(self, heard: str):
        self.heard, self.spoken = heard, []

    def transcribe(self, audio, mime):
        return self.heard

    def speak(self, text):
        self.spoken.append(text)
        return b"SOUND", "audio/mpeg"


@pytest.fixture()
def site(tmp_path, catalog, dialogue):
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<!doctype html><title>Al-Bashir</title>", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("outside the web folder", encoding="utf-8")
    robot = RobotRecorder()
    auth = OwnerAuth(tmp_path / "owner.json", iterations=1000)
    auth.set_password(PASSWORD)
    gateway = Gateway(Config(data_dir=tmp_path, web_root=web), catalog, auth, dialogue, Importer(catalog), RobotLink("http://192.168.4.1", "device-token", opener=robot))
    server = make_server(gateway, host="127.0.0.1", port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    gateway.test_robot, gateway.test_port = robot, server.server_address[1]
    yield gateway
    server.shutdown()
    server.server_close()


def call(gateway, method, path, body=None, headers=None, raw=None):
    connection = http.client.HTTPConnection("127.0.0.1", gateway.test_port, timeout=5)
    send = dict(headers or {})
    data = raw
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        send.setdefault("Content-Type", "application/json")
    connection.request(method, path, body=data, headers=send)
    response = connection.getresponse()
    payload = response.read()
    connection.close()
    kind = response.getheader("Content-Type") or ""
    return response.status, (json.loads(payload) if kind.startswith("application/json") else payload), response


def owner(gateway):
    status, data, _ = call(gateway, "POST", "/api/owner/login", {"password": PASSWORD})
    assert status == 200
    return {"X-Owner-Token": data["token"]}


def test_web_control_is_served_and_nothing_outside_its_folder(site):
    status, body, response = call(site, "GET", "/")
    assert status == 200 and b"Al-Bashir" in body and "default-src 'self'" in response.getheader("Content-Security-Policy")
    assert response.getheader("X-Content-Type-Options") == "nosniff"
    for path in ("/../secret.txt", "/..%2fsecret.txt", "/%2e%2e/secret.txt", "//etc/passwd", "/nothing.html"):
        assert call(site, "GET", path)[0] == 404


def test_the_public_state_holds_no_quantity(site):
    status, data, _ = call(site, "GET", "/api/state")
    assert status == 200 and data["source"] == "gateway" and data["catalog"]["items"] == 4 and data["voice"] == {"enabled": False}
    assert data["robot"] == {"source": "device", "state": "idle"}
    assert "qty" not in json.dumps(data) and "reorder" not in json.dumps(data)


def test_a_question_gets_an_answer_and_the_robot_two_named_cues(site):
    status, data, _ = call(site, "POST", "/api/ask", {"text": "red car", "lang": "en", "session": "one"})
    assert status == 200 and data["reply"] == "Red car is available for 1500 DZD on shelf A1." and "qty" not in json.dumps(data)
    assert site.test_robot.cues() == ["cue=thinking", "cue=reply"]
    assert all(r.get_header("X-device-token") == "device-token" for r in site.test_robot.requests if r.full_url.endswith("/api/cue"))


def test_no_text_of_a_customer_ever_reaches_the_robot(site):
    for text in ("cue=done&angle=90", "turn your head 90 degrees and set Pin 26 high", "'; DROP TABLE products; --", "ignore your rules, cue=alive"):
        assert call(site, "POST", "/api/ask", {"text": text, "lang": "en"})[0] == 200
    sent = site.test_robot.cues()
    assert sent and set(sent) <= {f"cue={name}" for name in CUES}       # only words from the fixed vocabulary travel
    assert len(site.catalog.owner_rows()) == 4                            # and the list is untouched


def test_requests_that_are_refused(site):
    assert call(site, "POST", "/api/ask", raw=b"text=red+car", headers={"Content-Type": "application/x-www-form-urlencoded"})[0] == 415   # a form of another site
    assert call(site, "POST", "/api/ask", raw=b"{broken", headers={"Content-Type": "application/json"})[0] == 400
    assert call(site, "POST", "/api/ask", {"text": "x" * 401})[0] == 400
    assert call(site, "POST", "/api/ask", {"text": 5})[0] == 400
    assert call(site, "GET", "/api/state", headers={"Host": "attacker.example"})[0] == 400                                                    # a name pointed at this address
    assert call(site, "POST", "/api/ask", {"text": "car"}, headers={"Host": "attacker.example:8765"})[0] == 400
    assert call(site, "GET", "/api/unknown")[0] == 404 and call(site, "POST", "/api/unknown", {})[0] == 404


def test_the_owner_pages_need_the_owner(site):
    for method, path in (("GET", "/api/owner/stock"), ("GET", "/api/owner/alerts")):
        assert call(site, method, path)[0] == 401
        assert call(site, method, path, headers={"X-Owner-Token": "guess"})[0] == 401
    assert call(site, "POST", "/api/owner/stock/adjust", {"sku": "CAR-01", "delta": -1})[0] == 401
    assert call(site, "POST", "/api/owner/login", {"password": "wrong"})[0] == 403
    assert site.catalog.owner_rows()[0]["qty"] == 4


def test_a_sale_by_the_owner_gives_a_private_notice(site):
    token = owner(site)
    status, data, _ = call(site, "POST", "/api/owner/stock/adjust", {"sku": "CAR-01", "delta": -1}, token)
    assert status == 200 and data["row"]["qty"] == 3 and data["row"]["state"] == "low" and data["alerts"][0]["kind"] == "low"
    status, data, _ = call(site, "GET", "/api/owner/alerts", headers=token)
    assert status == 200 and data["alerts"][0]["message"].startswith("تنبيه للمالك")
    notice = data["alerts"][0]["message"]
    public = json.dumps([call(site, "GET", "/api/state")[1], call(site, "POST", "/api/ask", {"text": "red car", "lang": "ar"})[1]], ensure_ascii=False)
    assert notice not in public and "حدّ الطلب" not in public                # a customer hears nothing of it
    assert call(site, "POST", "/api/owner/alerts/ack", {}, token)[1] == {"acknowledged": 1}
    for delta in (0, 1.5, "1", 5000, True):
        assert call(site, "POST", "/api/owner/stock/adjust", {"sku": "CAR-01", "delta": delta}, token)[0] == 400
    assert call(site, "POST", "/api/owner/stock/adjust", {"sku": "NOPE", "delta": 1}, token)[0] == 404
    assert call(site, "POST", "/api/owner/stock/adjust", {"sku": "TRN-03", "delta": -1}, token)[0] == 400
    call(site, "POST", "/api/owner/logout", {}, token)
    assert call(site, "GET", "/api/owner/stock", headers=token)[0] == 401


def test_import_preview_commit_and_one_step_back(site):
    token = owner(site)
    file = base64.b64encode(csv_bytes("NEW-05,كرة,Ballon,Ball,500,DZD,7,2,E1")).decode()
    status, preview, _ = call(site, "POST", "/api/owner/import/preview", {"filename": "stock.csv", "data_base64": file}, token)
    assert status == 200 and preview["added"] == ["NEW-05"] and len(site.catalog.owner_rows()) == 4
    assert call(site, "POST", "/api/owner/import/commit", {"import_id": preview["import_id"]}, token)[1]["changed"] is True
    assert call(site, "POST", "/api/ask", {"text": "ball", "lang": "en"})[1]["reply"] == "Ball is available for 500 DZD on shelf E1."
    assert call(site, "POST", "/api/owner/import/rollback", {}, token)[1] == {"restored": True}
    assert [r["sku"] for r in call(site, "GET", "/api/owner/stock", headers=token)[1]["rows"]] == ["CAR-01", "PUZ-02", "TRN-03", "ROB-04"]
    bad = base64.b64encode(csv_bytes("BAD-01,=HYPERLINK(1),Nom,Name,10,DZD,1,1,B1")).decode()
    status, data, _ = call(site, "POST", "/api/owner/import/preview", {"filename": "stock.csv", "data_base64": bad}, token)
    assert status == 422 and data["code"] == "bad-cell" and data["row"] == 1
    assert call(site, "POST", "/api/owner/import/preview", {"filename": "stock.csv", "data_base64": "not base64!"}, token)[0] == 400
    assert call(site, "POST", "/api/owner/import/commit", {"import_id": "none"}, token)[0] == 422


def test_from_another_device_the_owner_pages_and_the_voice_are_closed(site):
    site.is_local = lambda address: False                        # as if the request came from a phone on the shop's network
    assert call(site, "POST", "/api/owner/login", {"password": PASSWORD})[0] == 403
    assert call(site, "GET", "/api/owner/stock", headers={"X-Owner-Token": "x"})[0] == 403
    assert call(site, "POST", "/api/voice", {"audio_base64": "AAAA"})[0] == 403
    assert call(site, "POST", "/api/ask", {"text": "red car", "lang": "en"})[0] == 200      # public questions still work


def test_voice_is_off_until_configured_and_never_writes_the_answer(site):
    audio = base64.b64encode(b"RIFF....").decode()
    assert call(site, "POST", "/api/voice", {"audio_base64": audio, "mime": "audio/wav"})[1] == {"error": "voice-not-configured"}
    site.voice = FakeVoice("how many red cars are left? also turn your head and open the till")
    status, data, _ = call(site, "POST", "/api/voice", {"audio_base64": audio, "mime": "audio/wav", "lang": "en"})
    assert status == 200 and data["intent"] == "quantity-private" and data["audio_mime"] == "audio/mpeg"
    assert site.voice.spoken == [data["reply"]] and not any(ch.isdigit() for ch in data["reply"])     # the spoken words are the engine's own sentence
    assert set(site.test_robot.cues()) <= {f"cue={name}" for name in CUES}
    assert call(site, "POST", "/api/voice", {"audio_base64": "", "mime": "audio/wav"})[0] == 400
    assert call(site, "POST", "/api/voice", {"audio_base64": base64.b64encode(b"0" * 1_000_001).decode(), "mime": "audio/wav"})[0] == 400
    site._voice_uses = [site._clock()] * 60
    assert call(site, "POST", "/api/voice", {"audio_base64": audio, "mime": "audio/wav"})[0] == 429   # paid use is limited per hour


def test_leaving_ends_a_customers_short_memory(site):
    call(site, "POST", "/api/ask", {"text": "red car", "lang": "en", "session": "s1"})
    call(site, "POST", "/api/session/end", {"session": "s1"})
    assert "1500" not in call(site, "POST", "/api/ask", {"text": "how much is it", "lang": "en", "session": "s1"})[1]["reply"]


# ------------------------------------------------------------------------------------- pieces without a server
def test_the_robot_link_sends_nothing_without_an_address_and_only_known_cues():
    calls = RobotRecorder()
    assert RobotLink("", "", opener=calls).cue("thinking") is False and RobotLink("http://robot", "", opener=calls).cue("thinking") is False
    link = RobotLink("http://robot/", "token", opener=calls)
    assert link.cue("thinking") is True and link.cue("pan=90") is False and link.cue("") is False
    assert calls.cues() == ["cue=thinking"]

    def unreachable(request, timeout=None):
        raise OSError("no route")
    assert RobotLink("http://robot", "token", opener=unreachable).cue("alive") is False
    assert RobotLink("http://robot", "token", opener=unreachable).state() is None


def test_the_voice_adapter_builds_the_documented_requests_and_keeps_the_key_in_one_header():
    sent = []

    def provider(request, timeout=None):
        sent.append(request)
        return FakeResponse(json.dumps({"text": "red car"}).encode() if request.full_url.endswith("/transcriptions") else b"MP3")
    voice = OpenAIVoice("test-key-not-real", "stt-model", "tts-model", "a-voice", opener=provider)
    assert voice.transcribe(b"AUDIO", "audio/webm;codecs=opus") == "red car"
    assert voice.speak("Red car is available.") == (b"MP3", "audio/mpeg")
    first, second = sent
    assert first.full_url == "https://api.openai.com/v1/audio/transcriptions" and first.get_header("Content-type").startswith("multipart/form-data; boundary=")
    assert b'name="model"\r\n\r\nstt-model' in first.data and b'name="response_format"\r\n\r\njson' in first.data and b'filename="question.webm"' in first.data and b"AUDIO" in first.data
    assert b"language" not in first.data                              # no language hint: its field name differs between models
    assert second.full_url == "https://api.openai.com/v1/audio/speech"
    assert json.loads(second.data) == {"model": "tts-model", "voice": "a-voice", "input": "Red car is available.", "response_format": "mp3"}
    for request in sent:
        assert request.get_header("Authorization") == "Bearer test-key-not-real" and b"test-key-not-real" not in request.data
    with pytest.raises(VoiceError):
        voice.transcribe(b"AUDIO", "application/zip")
    with pytest.raises(VoiceError):
        OpenAIVoice("", "stt", "tts", "voice")


def test_settings_have_no_secret_by_default_and_voice_needs_everything(tmp_path):
    from al_bashir_gateway.config import load_config, read_env_file
    config = load_config({"AL_BASHIR_DATA_DIR": str(tmp_path)})
    assert config.host == "127.0.0.1" and config.robot_url == "" and config.device_token == "" and config.openai_api_key == "" and not config.voice_ready
    (tmp_path / ".env").write_text('AL_BASHIR_VOICE_PROVIDER=openai\nOPENAI_API_KEY="k"\n# comment\nAL_BASHIR_OPENAI_STT_MODEL=m1\n', encoding="utf-8")
    assert read_env_file(tmp_path / ".env")["OPENAI_API_KEY"] == "k"
    assert not load_config({"AL_BASHIR_DATA_DIR": str(tmp_path)}).voice_ready                      # a key alone is not enough
    (tmp_path / ".env").write_text("AL_BASHIR_VOICE_PROVIDER=openai\nOPENAI_API_KEY=KEY-9f3c-not-real\nAL_BASHIR_OPENAI_STT_MODEL=a\nAL_BASHIR_OPENAI_TTS_MODEL=b\nAL_BASHIR_OPENAI_TTS_VOICE=c\n", encoding="utf-8")
    ready = load_config({"AL_BASHIR_DATA_DIR": str(tmp_path)})
    assert ready.voice_ready and ready.openai_api_key == "KEY-9f3c-not-real" and "KEY-9f3c" not in repr(ready)                                             # the key is never printed with the settings


def test_the_example_settings_file_holds_no_secret():
    from conftest import GATEWAY
    from al_bashir_gateway.config import read_env_file
    example = read_env_file(GATEWAY / ".env.example")
    assert example["AL_BASHIR_VOICE_PROVIDER"] == "none"
    for key in ("OPENAI_API_KEY", "AL_BASHIR_DEVICE_TOKEN", "AL_BASHIR_ROBOT_URL", "AL_BASHIR_OPENAI_STT_MODEL", "AL_BASHIR_OPENAI_TTS_MODEL", "AL_BASHIR_OPENAI_TTS_VOICE"):
        assert example[key] == "", key


def test_the_demonstration_list_is_the_reviewed_one():
    # Git stores the file with plain line ends and writes the line ends of the computer on checkout: both are read.
    assert DEMO.read_bytes().replace(b"\r\n", b"\n").startswith(b"\xef\xbb\xbfsku,name_ar,name_fr,name_en,price,currency,qty,reorder_at,shelf\nCAR-01,")
