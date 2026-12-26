"""船擎智检 Flask 服务：静态站点 + 故障问答 / 知识 / 监测 API。"""

from __future__ import annotations

import os
import time
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from .graph_store import graph_store
from .knowledge_data import KNOWLEDGE
from .ontology import ontology_schema
from .qa_chain import answer_chain, runtime_info
from .local_llm import preload_local_llm
from .sensors import sensor_store
from .settings import settings_store
from .vector_store import configured_mode, get_retriever, rebuild_index

FRONTEND_DIR = Path(__file__).resolve().parent.parent

app = Flask(__name__, static_folder=None)


@app.after_request
def _add_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.get("/api/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "marine-insight-api",
            "knowledge_count": len(KNOWLEDGE),
            "retriever": configured_mode(),
            "graph": graph_store.stats(),
            "llm_configured": runtime_info()["available"] or bool(
                settings_store.get("llm_base_url") and settings_store.get("llm_api_key")
            ),
            "local_llm": runtime_info(),
            "timestamp": int(time.time()),
        }
    )


@app.get("/api/knowledge")
def knowledge_list():
    query = request.args.get("query", "").strip()
    category = request.args.get("category", "").strip()
    limit = max(1, min(int(request.args.get("limit", 20)), 100))
    offset = max(0, int(request.args.get("offset", 0)))
    items = get_retriever().search(query, category)
    return jsonify({
        "items": items[offset:offset + limit],
        "total": len(items),
        "limit": limit,
        "offset": offset,
    })


@app.get("/api/knowledge/<entry_id>")
def knowledge_detail(entry_id: str):
    entry = next((item for item in KNOWLEDGE if item["id"] == entry_id), None)
    if not entry:
        return jsonify({"error": "not found"}), 404
    return jsonify(entry)


@app.post("/api/query")
def query():
    started_at = time.perf_counter()
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", "")).strip()
    if not question:
        return jsonify({"error": "question is required"}), 400
    answer = answer_chain.invoke(question)
    answer["elapsed_ms"] = round((time.perf_counter() - started_at) * 1000, 1)
    return jsonify(answer)


@app.get("/api/graph/stats")
def graph_stats():
    return jsonify(graph_store.stats())


@app.get("/api/graph/ontology")
def graph_ontology():
    return jsonify(ontology_schema())


@app.get("/api/graph/subgraph/<entry_id>")
def graph_subgraph(entry_id: str):
    return jsonify(graph_store.subgraph(entry_id))


@app.get("/api/settings")
def get_settings():
    return jsonify(settings_store.all(mask_secret=True))


@app.put("/api/settings")
def update_settings():
    payload = request.get_json(silent=True) or {}
    saved = settings_store.update(payload)
    rebuild_index()
    return jsonify(saved)


@app.post("/api/rebuild-index")
def rebuild():
    rebuild_index()
    return jsonify({"status": "ok", "retriever": get_retriever().name, "knowledge_count": len(KNOWLEDGE)})


@app.get("/api/monitoring")
def monitoring():
    snapshot = sensor_store.snapshot()
    metrics = snapshot.get("metrics", [])
    equipment = []
    for metric in metrics:
        if metric["id"] == "me-lube-pressure":
            equipment.append({
                "id": "main-engine",
                "name": "主机滑油系统",
                "code": "ME-LUBE-01",
                "status": metric["status"],
                "status_text": {"normal": "正常", "warning": "关注", "danger": "告警"}[metric["status"]],
                "reading": str(metric["value"]),
                "unit": metric["unit"],
                "label": "供油压力",
                "delta": f"较阈值低 {round((1 - metric['value'] / metric['min']) * 100)}%" if metric["value"] < metric["min"] else "接近阈值",
            })
        elif metric["id"] == "tc-vibration":
            equipment.append({
                "id": "turbocharger",
                "name": "主增压器",
                "code": "TC-A-01",
                "status": metric["status"],
                "status_text": {"normal": "正常", "warning": "关注", "danger": "告警"}[metric["status"]],
                "reading": "12,680",
                "unit": "r/min",
                "label": "转子转速 · 振动 " + f"{metric['value']} {metric['unit']}",
                "delta": "波动范围 1.8%",
            })
        elif metric["id"] == "sw-cooling-flow":
            equipment.append({
                "id": "cooling",
                "name": "海水冷却系统",
                "code": "SW-CLG-01",
                "status": metric["status"],
                "status_text": {"normal": "正常", "warning": "关注", "danger": "告警"}[metric["status"]],
                "reading": str(metric["value"]),
                "unit": metric["unit"],
                "label": "冷却流量",
                "delta": f"较基线低 {round((1 - metric['value'] / metric['baseline']) * 100)}%" if metric["value"] < metric["baseline"] else "接近基线",
            })
        elif metric["id"] == "me-lube-temperature":
            equipment.append({
                "id": "steering",
                "name": "舵机液压系统",
                "code": "ST-HYD-02",
                "status": "normal",
                "status_text": "正常",
                "reading": "16.2",
                "unit": "MPa",
                "label": f"工作压力 · 滑油温度 {metric['value']} {metric['unit']}",
                "delta": "波动范围 0.4%",
            })

    if not equipment:
        status_text = {"normal": "正常", "warning": "关注", "danger": "告警"}
        for index, metric in enumerate(metrics[:4]):
            equipment.append({
                "id": metric["id"],
                "name": metric["name"],
                "code": f"UCI-{index + 1:02d}",
                "status": metric["status"],
                "status_text": status_text.get(metric["status"], "正常"),
                "reading": str(metric["value"]),
                "unit": metric["unit"],
                "label": "实时值",
                "delta": "外部公开数据集",
            })

    alert_map = {"warning": "warning", "danger": "danger", "normal": "info"}
    alerts = []
    for metric in metrics:
        if metric["status"] != "normal":
            alerts.append({
                "level": metric["status"],
                "title": f"{metric['name']}{'低于预警阈值' if metric.get('value', 0) < metric.get('min', 0) else '偏离基线'}",
                "detail": f"{metric['name']} 当前 {metric['value']} {metric['unit']}，来源：{snapshot.get('source', 'simulation')}。",
                "time": snapshot.get("generated_at", ""),
            })
    return jsonify({
        "refreshed_at": snapshot.get("generated_at", ""),
        "source": snapshot.get("source", "simulation"),
        "vessel": snapshot.get("vessel", ""),
        "metrics": metrics,
        "equipment": equipment,
        "alerts": alerts,
    })


@app.get("/api/sensors")
def sensors():
    return jsonify(sensor_store.snapshot())


@app.post("/api/sensors/refresh")
def sensors_refresh():
    return jsonify(sensor_store.refresh())


@app.post("/api/sensors/ingest")
def sensors_ingest():
    payload = request.get_json(silent=True) or {}
    try:
        return jsonify(sensor_store.ingest(payload))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def static_files(filename: str):
    target = FRONTEND_DIR / filename
    if target.is_file():
        return send_from_directory(FRONTEND_DIR, filename)
    return send_from_directory(FRONTEND_DIR, "index.html")


if __name__ == "__main__":
    port = int(os.getenv("PORT", "4173"))
    if os.getenv("MARINE_PRELOAD_LOCAL_LLM", "1").strip().lower() not in {"0", "false", "off"}:
        warmup_started = time.perf_counter()
        preloaded = preload_local_llm()
        print(f"local LLM preload: loaded={preloaded.get('loaded')} seconds={preloaded.get('seconds')}")
        try:
            get_retriever().rank("主机滑油压力", limit=1)
            print(f"hybrid retriever preload: seconds={round(time.perf_counter() - warmup_started, 3)}")
        except Exception as exc:
            print(f"hybrid retriever preload skipped: {exc}")
    app.run(host="127.0.0.1", port=port, debug=False)
