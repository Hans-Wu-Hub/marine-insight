"""船端遥测模拟器：以 1 Hz 生成贴近真实工况的数据。"""

from __future__ import annotations

import math
import time
from datetime import datetime

from flask import Flask, jsonify

app = Flask(__name__)


def snapshot():
    t = time.time()
    wave = math.sin(t / 18)
    return {
        "vessel": "“远海”轮",
        "source": "ship-edge-simulator",
        "generated_at": datetime.now().strftime("%H:%M:%S"),
        "metrics": [
            {
                "id": "me-lube-pressure",
                "name": "主机滑油压力",
                "unit": "MPa",
                "value": round(0.18 + 0.012 * wave + 0.003 * math.sin(t / 7), 2),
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
                "value": round(69.2 + 0.5 * math.sin(t / 23), 1),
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
                "value": round(3.4 + 0.3 * math.sin(t / 11), 2),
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
                "value": round(38.6 + 0.8 * math.sin(t / 15) - 0.25, 2),
                "min": 40,
                "max": 55,
                "baseline": 44,
                "status": "danger",
                "trend": "down",
            },
        ],
    }


@app.get("/api/telemetry")
def telemetry():
    return jsonify(snapshot())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080, debug=False)
