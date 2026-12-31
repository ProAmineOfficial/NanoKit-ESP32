# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The one thing the gateway may tell the robot: a named cue.

`thinking`, `reply`, `done` and `alive` are the whole vocabulary. The robot chooses its own face, light and head
movement for each of them. No text, no angle and no pin name ever travels on this link, so nothing a customer
typed and nothing a model wrote can become a command. Without a robot address in the settings nothing is sent.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

CUES = ("alive", "thinking", "reply", "done")
TIMEOUT_SECONDS = 0.8


class RobotLink:
    def __init__(self, url: str = "", device_token: str = "", opener=None):
        self._url = url.rstrip("/")
        self._token = device_token
        self._open = opener or urllib.request.urlopen

    @property
    def configured(self) -> bool:
        return bool(self._url and self._token)

    def cue(self, name: str) -> bool:
        """Send one cue. False when no robot is configured, the cue is not in the vocabulary or the robot did not answer."""
        if name not in CUES or not self.configured:
            return False
        request = urllib.request.Request(f"{self._url}/api/cue", data=urllib.parse.urlencode({"cue": name}).encode("ascii"), method="POST",
                                         headers={"X-Device-Token": self._token, "Content-Type": "application/x-www-form-urlencoded"})
        try:
            with self._open(request, timeout=TIMEOUT_SECONDS) as response:
                return 200 <= response.status < 300
        except (urllib.error.URLError, OSError, ValueError):
            return False

    def state(self) -> dict | None:
        """What the robot reports about itself, or None. Read only."""
        if not self._url:
            return None
        try:
            with self._open(urllib.request.Request(f"{self._url}/api/state"), timeout=TIMEOUT_SECONDS) as response:
                data = json.loads(response.read(8192).decode("utf-8"))
                return data if isinstance(data, dict) and data.get("source") == "device" else None
        except (urllib.error.URLError, OSError, ValueError):
            return None
