# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Optional voice providers. None is used unless the owner configured one: the gateway answers in writing without them."""
from __future__ import annotations

from typing import Protocol


class VoiceProvider(Protocol):
    """Speech to text and text to speech, nothing else. The words of the answer never come from a provider."""

    def transcribe(self, audio: bytes, mime: str) -> str: ...

    def speak(self, text: str) -> tuple[bytes, str]: ...
