# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Optional voice through the OpenAI API: speech to text for the question, text to speech for the answer.

STATUS: written from the public API reference and NOT RUN. This delivery had no key and no permission for paid
usage, so not one request was sent to the provider. Treat it as untested until the owner tried it with his own key.

What it does and what it cannot do:
  - It turns one push-to-talk recording into text (POST /v1/audio/transcriptions, multipart form: file, model,
    response_format) and one answer into sound (POST /v1/audio/speech, JSON: model, voice, input, response_format).
  - The answer itself is always made by dialogue.py from the shop's list and the reviewed sentences. No model writes
    a price, a shelf or a sentence, so a model cannot invent one.
  - No language hint is sent with a recording: the name of that field differs between transcription models, and a
    wrong field is refused by the API.
  - Each use is paid by the owner of the key. The gateway limits how many recordings it accepts per hour.
  - The key is read from the data folder of the gateway or from the environment of the shop's computer. It is never
    written to the firmware, to Web Control, to the repository or to a log.

The model names and the voice are settings without a default, because providers retire models: the owner copies the
current names from the provider's documentation into the .env file (docs/Gateway_Setup.md).
"""
from __future__ import annotations

import json
import secrets
import urllib.error
import urllib.request

API = "https://api.openai.com/v1"
TIMEOUT_SECONDS = 20
MAX_TEXT = 600
EXTENSIONS = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/wav": "wav", "audio/x-wav": "wav", "audio/mpeg": "mp3", "audio/mp4": "m4a"}


class VoiceError(RuntimeError):
    pass


class OpenAIVoice:
    def __init__(self, api_key: str, stt_model: str, tts_model: str, tts_voice: str, opener=None):
        if not (api_key and stt_model and tts_model and tts_voice):
            raise VoiceError("voice is not configured")
        self._key, self._stt, self._tts, self._voice = api_key, stt_model, tts_model, tts_voice
        self._open = opener or urllib.request.urlopen

    def _send(self, path: str, body: bytes, content_type: str) -> bytes:
        request = urllib.request.Request(f"{API}{path}", data=body, method="POST", headers={"Authorization": f"Bearer {self._key}", "Content-Type": content_type})
        try:
            with self._open(request, timeout=TIMEOUT_SECONDS) as response:
                return response.read(4_000_000)
        except urllib.error.HTTPError as error:
            raise VoiceError(f"the provider refused the request (HTTP {error.code})") from None   # the body may repeat the request: not logged
        except (urllib.error.URLError, OSError) as error:
            raise VoiceError(f"the provider could not be reached ({type(error).__name__})") from None

    def transcribe(self, audio: bytes, mime: str) -> str:
        kind = mime.split(";", 1)[0].strip().lower()
        if kind not in EXTENSIONS:
            raise VoiceError("this kind of recording is not accepted")
        boundary = "----albashir" + secrets.token_hex(12)
        parts = []
        for name, value in (("model", self._stt), ("response_format", "json")):
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode("utf-8"))
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="question.{EXTENSIONS[kind]}"\r\nContent-Type: {kind}\r\n\r\n'.encode("utf-8") + audio + b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode("utf-8"))
        answer = self._send("/audio/transcriptions", b"".join(parts), f"multipart/form-data; boundary={boundary}")
        try:
            return str(json.loads(answer.decode("utf-8"))["text"])
        except (ValueError, KeyError, UnicodeDecodeError):
            raise VoiceError("the provider's answer could not be read") from None

    def speak(self, text: str) -> tuple[bytes, str]:
        body = json.dumps({"model": self._tts, "voice": self._voice, "input": text[:MAX_TEXT], "response_format": "mp3"}).encode("utf-8")
        return self._send("/audio/speech", body, "application/json"), "audio/mpeg"
