"""API 冒烟测试：逐个校验核心接口。"""

from __future__ import annotations

from .app import app


def run() -> dict:
    client = app.test_client()
    checks = []

    health = client.get("/api/health")
    checks.append(("GET /api/health", health.status_code == 200))

    knowledge = client.get("/api/knowledge?limit=5&offset=0").get_json()
    checks.append(("GET /api/knowledge 分页", knowledge["total"] >= 500 and len(knowledge["items"]) == 5))

    query = client.post("/api/query", json={"question": "海水冷却泵流量下降"}).get_json()
    checks.append(("POST /api/query 命中", query.get("matched_id") == "KB-00412"))
    checks.append(("POST /api/query 实时工况", len(query.get("live_metrics", [])) >= 1))

    monitoring = client.get("/api/monitoring").get_json()
    checks.append(("GET /api/monitoring", len(monitoring.get("equipment", [])) == 4))

    sensors = client.post("/api/sensors/refresh").get_json()
    checks.append(("POST /api/sensors/refresh", len(sensors.get("metrics", [])) == 4))

    settings = client.get("/api/settings").get_json()
    checks.append(("GET /api/settings", "retriever" in settings))

    index = client.get("/").get_data(as_text=True)
    checks.append(("GET / 前端入口", "船擎智检" in index))

    return {
        "passed": sum(1 for _, ok in checks if ok),
        "total": len(checks),
        "checks": [{"name": name, "ok": ok} for name, ok in checks],
    }


if __name__ == "__main__":
    result = run()
    for check in result["checks"]:
        print(("PASS" if check["ok"] else "FAIL"), check["name"])
    print(f"{result['passed']}/{result['total']} 项通过")
    raise SystemExit(0 if result["passed"] == result["total"] else 1)
