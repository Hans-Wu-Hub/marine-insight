"""运行时设置：模型、传感器与检索配置，可经 API 修改并持久化到本地。"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SETTINGS_FILE = DATA_DIR / "settings.json"

DEFAULTS = {
    "llm_base_url": "",
    "llm_api_key": "",
    "llm_model": "gpt-4o-mini",
    "sensor_url": "",
    "sensor_token": "",
    "sensor_interval": 10,
    "retriever": "semantic",
    "deep_search": True,
}


class SettingsStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._values = self._load()

    def _load(self) -> dict:
        values = dict(DEFAULTS)
        if SETTINGS_FILE.exists():
            try:
                values.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass
        return values

    def all(self, mask_secret: bool = True) -> dict:
        values = dict(self._values)
        if mask_secret and values.get("llm_api_key"):
            values["llm_api_key"] = "••••••••" + values["llm_api_key"][-4:]
        if mask_secret and values.get("sensor_token"):
            values["sensor_token"] = "••••••••" + values["sensor_token"][-4:]
        return values

    def update(self, payload: dict) -> dict:
        allowed = set(DEFAULTS)
        with self._lock:
            for key, value in payload.items():
                if key not in allowed:
                    continue
                if key == "llm_api_key":
                    secret = str(value).strip()
                    if not secret or secret.startswith("••"):
                        continue
                    self._values[key] = secret
                    continue
                if key in {"llm_base_url", "llm_api_key", "llm_model", "sensor_url", "sensor_token", "retriever"}:
                    self._values[key] = str(value).strip()
                elif key == "sensor_interval":
                    self._values[key] = max(1, int(value))
                elif key == "deep_search":
                    self._values[key] = bool(value)
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            SETTINGS_FILE.write_text(
                json.dumps(self._values, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        return self.all(mask_secret=True)

    def get(self, key: str, default=None):
        return self._values.get(key, default)


settings_store = SettingsStore()


def env_value(name: str, fallback: str) -> str:
    return os.getenv(name, "").strip() or fallback
