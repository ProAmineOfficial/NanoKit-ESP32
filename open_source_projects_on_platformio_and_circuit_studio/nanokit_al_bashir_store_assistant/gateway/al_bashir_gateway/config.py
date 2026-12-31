# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Settings of the gateway. All of them have a safe default, and no secret has a default at all.

The shop's data (the list, the notices, the hash of the owner's password) lives in a data folder outside the
repository: AL_BASHIR_DATA_DIR, or `.al_bashir_gateway` in the user's home folder. The optional `.env` file is read
from that folder, never from the repository, so a key cannot be committed by accident.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]            # .../nanokit_al_bashir_store_assistant


def read_env_file(path: Path) -> dict[str, str]:
    """KEY=VALUE lines. No expansion, no command, no quoting rules beyond one pair of quotes."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


@dataclass
class Config:
    data_dir: Path
    host: str = "127.0.0.1"
    port: int = 8765
    web_root: Path = PROJECT / "firmware" / "web_control"
    resources: Path = PROJECT / "resources"
    robot_url: str = ""
    device_token: str = field(default="", repr=False)
    stale_after_days: float = 14.0
    voice_provider: str = "none"
    openai_api_key: str = field(default="", repr=False)
    openai_stt_model: str = ""
    openai_tts_model: str = ""
    openai_tts_voice: str = ""

    @property
    def database(self) -> Path:
        return self.data_dir / "store.sqlite3"

    @property
    def owner_record(self) -> Path:
        return self.data_dir / "owner.json"

    @property
    def voice_ready(self) -> bool:
        """Voice stays off until the owner chose the provider AND gave a key AND named both models."""
        return self.voice_provider == "openai" and bool(self.openai_api_key and self.openai_stt_model and self.openai_tts_model and self.openai_tts_voice)


def load_config(environment: dict[str, str] | None = None) -> Config:
    environment = dict(os.environ if environment is None else environment)
    data_dir = Path(environment.get("AL_BASHIR_DATA_DIR") or (Path.home() / ".al_bashir_gateway")).expanduser()
    merged = {**read_env_file(data_dir / ".env"), **{k: v for k, v in environment.items() if k.startswith(("AL_BASHIR_", "OPENAI_"))}}
    get = lambda key, default="": (merged.get(key) or default).strip()  # noqa: E731
    return Config(
        data_dir=data_dir,
        host=get("AL_BASHIR_HOST", "127.0.0.1"),
        port=int(get("AL_BASHIR_PORT", "8765")),
        robot_url=get("AL_BASHIR_ROBOT_URL"),
        device_token=get("AL_BASHIR_DEVICE_TOKEN"),
        stale_after_days=float(get("AL_BASHIR_STALE_AFTER_DAYS", "14")),
        voice_provider=get("AL_BASHIR_VOICE_PROVIDER", "none").lower(),
        openai_api_key=get("OPENAI_API_KEY"),
        openai_stt_model=get("AL_BASHIR_OPENAI_STT_MODEL"),
        openai_tts_model=get("AL_BASHIR_OPENAI_TTS_MODEL"),
        openai_tts_voice=get("AL_BASHIR_OPENAI_TTS_VOICE"),
    )
