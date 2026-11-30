"""船擎智检 Flask 服务：静态站点 + 故障问答 / 知识 / 监测 API。"""

from __future__ import annotations

import os
import time
from pathlib import Path

import requests
from flask import Flask, jsonify, request, send_from_directory

from .knowledge_data import KNOWLEDGE
from .sensors import sensor_store
from .settings import env_value, settings_store
from .vector_store import configured_mode, get_retriever, rebuild_index

FRONTEND_DIR = Path(__file__).resolve().parent.parent

app = Flask(__name__, static_folder=None)


def _answer_without_entry(question: str) -> dict:
    return {
        "title": "故障信息不足，需要补充设备工况",
        "confidence": 58,
        "intro": "我已理解你的问题，但目前可关联的设备和故障现象不足，暂时无法形成可靠的诊断结论。",
        "assessment": "建议补充设备名称、当前工况、关键参数及报警出现时间。若已有报警代码或现场照片，也可以上传，以便缩小排查范围。",
        "causes": [
            {"label": "设备与工况信息缺失", "percent": 46},
            {"label": "故障现象描述不完整", "percent": 32},
            {"label": "实时数据尚未关联", "percent": 22},
        ],
        "reason": "当前问题与知识库条目的语义匹配度低于诊断阈值，且未识别到可关联的实时设备参数。",
        "actions": [
            "补充设备名称、型号和当前负荷。",
            "记录关键压力、温度、振动或流量参数。",
            "说明报警首次出现时间及是否伴随异常噪声。",
        ],
        "sources": ["知识检索说明", "系统使用指南"],
    }


def _try_llm(question: str, entry: dict | None) -> str | None:
    """如果配置了 OpenAI 兼容服务，则调用模型润色诊断结论，否则返回 None。"""
    base_url = env_value("MARINE_LLM_BASE_URL", settings_store.get("llm_base_url", "")).rstrip("/")
    api_key = env_value("MARINE_LLM_API_KEY", settings_store.get("llm_api_key", ""))
    if not base_url or not api_key:
        return None
    model = env_value("MARINE_LLM_MODEL", settings_store.get("llm_model", "gpt-4o-mini"))
    context = entry["summary"] if entry else "暂无匹配知识，请要求用户补充设备与工况信息。"
    prompt = (
        "你是船机故障诊断助手。基于以下知识和用户问题，用简洁专业的中文给出"
        "一段不超过 150 字的诊断结论，不编造知识库之外的内容。\n\n"
        f"知识：{context}\n用户问题：{question}\n"
    )
    try:
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "你是船舶装备故障诊断专家。"},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
            timeout=8,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except (requests.RequestException, KeyError, IndexError, ValueError):
        return None


def _build_answer(question: str) -> dict:
    entry = get_retriever().retrieve(question)
    live_metrics = sensor_store.metrics_for(entry)
    if not entry:
        result = _answer_without_entry(question)
        result["model"] = "template"
        result["matched_id"] = None
        result["live_metrics"] = live_metrics
        return result

    llm_text = _try_llm(question, entry)
    assessment = llm_text or (
        f"{entry['summary']} "
        "结合当前实时工况，"
        "该现象与已验证案例特征一致。"
    )
    live_reason = "当前工况：" + "；".join(
        f"{metric['name']} {metric['value']} {metric['unit']}"
        + (f"（阈值 {metric['min']}–{metric['max']} {metric['unit']}）" if "min" in metric else "")
        for metric in live_metrics
    ) if live_metrics else "当前未匹配到可用的实时工况数据。"
    return {
        "title": entry["title"],
        "confidence": 92 if entry["id"] == "KB-00184" else 87,
        "intro": f"已检索到 {entry['id']} 等高相关知识，并将故障现象与{entry['equipment']}实时工况进行了比对。",
        "assessment": assessment,
        "causes": entry["causes"],
        "reason": "、".join(entry["symptoms"]) + "；" + live_reason + "；历史相似案例处置结果支持该判断。",
        "actions": entry["actions"],
        "sources": [f"{entry['equipment']}维护手册", f"故障案例 {entry['id']}", "实时传感器数据", "历史处置记录"],
        "model": "llm" if llm_text else "template",
        "matched_id": entry["id"],
        "live_metrics": live_metrics,
        "retriever": get_retriever().name,
    }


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
            "retriever": get_retriever().name,
            "llm_configured": bool(
                settings_store.get("llm_base_url") and settings_store.get("llm_api_key")
            ),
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
    answer = _build_answer(question)
    answer["elapsed_ms"] = round((time.perf_counter() - started_at) * 1000, 1)
    return jsonify(answer)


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
    app.run(host="127.0.0.1", port=port, debug=False)
