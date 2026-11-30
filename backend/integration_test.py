"""端到端联调：模拟船端遥测服务 -> 传感器接入层 -> 问答 API。"""

from __future__ import annotations

import os
import threading
import time

os.environ["MARINE_SENSOR_URL"] = "http://127.0.0.1:8081/api/telemetry"

from tools.telemetry_simulator import app as simulator  # noqa: E402

from .app import app as marine_app  # noqa: E402


def run() -> dict:
    from werkzeug.serving import make_server

    server = make_server("127.0.0.1", 8081, simulator)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        client = marine_app.test_client()
        client.post("/api/query", json={"question": "预热"})
        client.post("/api/sensors/refresh")
        snapshot = client.get("/api/sensors").get_json()
        answer = client.post(
            "/api/query",
            json={"question": "主机滑油压力偏低且滑油温度升高"},
        ).get_json()
        return {
            "sensor_source": snapshot.get("source"),
            "metric_count": len(snapshot.get("metrics", [])),
            "matched_id": answer.get("matched_id"),
            "live_metric_count": len(answer.get("live_metrics", [])),
        }
    finally:
        server.shutdown()
        thread.join(timeout=2)


if __name__ == "__main__":
    result = run()
    print(result)
    assert result["sensor_source"] == "ship-edge-simulator"
    assert result["metric_count"] == 4
    assert result["matched_id"] == "KB-00184"
    assert result["live_metric_count"] >= 1
    print("集成测试通过")
