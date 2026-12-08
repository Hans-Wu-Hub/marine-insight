"""传感器数据接入层。

默认读取本地 JSON 快照并模拟缓慢漂移，若配置 ``MARINE_SENSOR_URL``，
则优先向该地址拉取实时工况数据。字段约定见 ``data/sensor_snapshot.json``。
"""

from __future__ import annotations

import json
import os
import random
import threading
from datetime import datetime
from pathlib import Path

import requests

from .settings import settings_store

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SNAPSHOT_FILE = DATA_DIR / "sensor_snapshot.json"


def _now() -> str:
    return datetime.now().strftime("%H:%M:%S")


class SensorStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._snapshot = self._load()
        self._start_poller()

    def _start_poller(self) -> None:
        if getattr(self, "_poller_started", False):
            return
        self._poller_started = True
        thread = threading.Thread(target=self._poll_loop, daemon=True)
        thread.start()

    def _poll_loop(self) -> None:
        while not self._stop_event.wait(self._poll_interval()):
            url = (
                os.getenv("MARINE_SENSOR_URL", "").strip()
                or settings_store.get("sensor_url", "").strip()
            )
            if url:
                self._fetch_remote()

    @staticmethod
    def _poll_interval() -> float:
        raw = os.getenv("MARINE_SENSOR_INTERVAL", "").strip()
        if raw:
            try:
                return max(1.0, float(raw))
            except ValueError:
                pass
        return max(1.0, float(settings_store.get("sensor_interval", 10)))

    def _load(self) -> dict:
        if SNAPSHOT_FILE.exists():
            try:
                return json.loads(SNAPSHOT_FILE.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
        return self._seed()

    @staticmethod
    def _seed() -> dict:
        return {
            "vessel": "“远海”轮",
            "source": "simulation",
            "generated_at": _now(),
            "metrics": [
                {
                    "id": "me-lube-pressure",
                    "name": "主机滑油压力",
                    "unit": "MPa",
                    "value": 0.18,
                    "min": 0.22,
                    "max": 0.45,
                    "baseline": 0.31,
                    "status": "warning",
                    "trend": "down",
                },
                {
                    "id": "me-lube-temperature",
                    "name": "主机滑油温度",
                    "unit": "°C",
                    "value": 69.2,
                    "min": 45,
                    "max": 68,
                    "baseline": 58,
                    "status": "warning",
                    "trend": "up",
                },
                {
                    "id": "tc-vibration",
                    "name": "增压器振动",
                    "unit": "mm/s",
                    "value": 3.4,
                    "min": 0,
                    "max": 6,
                    "baseline": 3.2,
                    "status": "normal",
                    "trend": "stable",
                },
                {
                    "id": "sw-cooling-flow",
                    "name": "海水冷却流量",
                    "unit": "m³/h",
                    "value": 38.6,
                    "min": 40,
                    "max": 55,
                    "baseline": 44,
                    "status": "danger",
                    "trend": "down",
                },
            ],
        }

    def snapshot(self) -> dict:
        with self._lock:
            return json.loads(json.dumps(self._snapshot))

    def refresh(self) -> dict:
        if self._fetch_remote():
            return self.snapshot()

        with self._lock:
            metrics = self._snapshot.get("metrics", [])
            for metric in metrics:
                value = float(metric.get("value", 0))
                step = (float(metric.get("max", value)) - float(metric.get("min", value))) * 0.012
                metric["value"] = round(max(0, value + random.uniform(-step, step)), 2)
                metric["status"] = self._status_for(metric)
            self._snapshot["source"] = "simulation"
            self._snapshot["generated_at"] = _now()
        return self.snapshot()

    @staticmethod
    def _status_for(metric: dict) -> str:
        value = float(metric.get("value", 0))
        low = float(metric.get("min", 0))
        high = float(metric.get("max", 0))
        if value < low or value > high:
            return "danger"
        threshold = (high - low) * 0.15
        if value < low + threshold or value > high - threshold:
            return "warning"
        return "normal"

    def _fetch_remote(self) -> bool:
        url = (
            os.getenv("MARINE_SENSOR_URL", "").strip()
            or settings_store.get("sensor_url", "").strip()
        )
        if not url:
            return False
        if url.startswith("uci://"):
            from .uci_naval import next_snapshot

            with self._lock:
                self._snapshot = next_snapshot()
            return True
        token = (
            os.getenv("MARINE_SENSOR_TOKEN", "").strip()
            or settings_store.get("sensor_token", "").strip()
        )
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        timeout = 5
        if os.getenv("MARINE_SENSOR_TIMEOUT", "").strip():
            try:
                timeout = max(1, int(os.getenv("MARINE_SENSOR_TIMEOUT", "5")))
            except ValueError:
                pass
        try:
            response = requests.get(url, headers=headers, timeout=timeout)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or "metrics" not in data:
                return False
            with self._lock:
                self._snapshot = data
                self._snapshot["source"] = data.get("source", "remote")
                self._snapshot["generated_at"] = _now()
            return True
        except (requests.RequestException, ValueError):
            return False

    def ingest(self, payload: dict) -> dict:
        if not isinstance(payload, dict) or not isinstance(payload.get("metrics"), list):
            raise ValueError("payload 必须包含 metrics 数组")
        metrics = []
        for item in payload["metrics"]:
            if not isinstance(item, dict) or "id" not in item:
                continue
            try:
                value = float(item.get("value", 0))
            except (TypeError, ValueError):
                value = 0.0
            metric = {
                "id": str(item["id"]),
                "name": str(item.get("name", item["id"])),
                "unit": str(item.get("unit", "")),
                "value": value,
                "min": float(item.get("min", 0)),
                "max": float(item.get("max", 0)),
                "baseline": float(item.get("baseline", value)),
                "trend": str(item.get("trend", "stable")),
            }
            metric["status"] = item.get("status") or self._status_for(metric)
            metrics.append(metric)
        with self._lock:
            self._snapshot = {
                "vessel": str(payload.get("vessel", "“远海”轮")),
                "source": str(payload.get("source", "push")),
                "generated_at": _now(),
                "metrics": metrics,
            }
        return self.snapshot()

    def metrics_for(self, entry: dict | None) -> list[dict]:
        snapshot = self.snapshot()
        if not entry:
            return [
                metric
                for metric in snapshot.get("metrics", [])
                if metric.get("status") in {"warning", "danger"}
            ]
        entry_id = entry["id"]
        if entry_id == "KB-00184":
            ids = {"me-lube-pressure", "me-lube-temperature"}
        elif entry_id == "KB-00217":
            ids = {"me-lube-temperature", "tc-vibration"}
        elif entry_id == "KB-00306":
            ids = {"tc-vibration"}
        elif entry_id == "KB-00412":
            ids = {"sw-cooling-flow", "me-lube-temperature"}
        elif entry_id == "KB-00538":
            ids = {"tc-vibration"}
        else:
            ids = set()
        return [metric for metric in snapshot.get("metrics", []) if metric.get("id") in ids]


sensor_store = SensorStore()
