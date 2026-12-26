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
    checks.append(("知识库包含电气系统", knowledge["total"] >= 645))

    graph = client.get("/api/graph/stats").get_json()
    checks.append(("图谱规模达标", graph.get("entity_count", 0) >= 500 and graph.get("relation_count", 0) >= 80))
    checks.append(("六类本体实体完整", len(graph.get("entity_types", {})) == 6))
    subgraph = client.get("/api/graph/subgraph/KB-200010").get_json()
    checks.append(("电气故障子图", len(subgraph.get("nodes", [])) >= 10 and any(link["relation"] == "SOLUTION_FOR" for link in subgraph.get("links", []))))

    query = client.post("/api/query", json={"question": "海水冷却泵流量下降"}).get_json()
    checks.append(("POST /api/query 命中", query.get("matched_id") == "KB-00412"))
    checks.append(("POST /api/query 实时工况", len(query.get("live_metrics", [])) >= 1))
    checks.append(("三路检索证据", query.get("retrieval_fusion") == "semantic+keyword+knowledge_graph" and "graph_score" in (query.get("retrieved") or [{}])[0]))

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
