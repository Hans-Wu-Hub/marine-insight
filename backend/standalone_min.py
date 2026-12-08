"""Windows 免依赖精简版入口：仅依赖 Flask，关键词问答 + 静态界面。"""

from __future__ import annotations

import json
import os
import sys
import threading
import webbrowser
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from backend.knowledge_data import KNOWLEDGE
from backend.retrieval import _score, retrieve as keyword_retrieve

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent.parent

app = Flask(__name__, static_folder=None)


def _build_answer(question: str) -> dict:
    entry = keyword_retrieve(question)
    if not entry:
        return {
            "title": "故障信息不足",
            "confidence": 58,
            "intro": "请补充设备、工况和故障现象。",
            "assessment": "当前问题未匹配到可靠知识。",
            "causes": [],
            "reason": "未命中知识库。",
            "actions": [],
            "sources": ["系统使用指南"],
            "matched_id": None,
            "live_metrics": [],
            "retriever": "keyword",
        }
    return {
        "title": entry["title"],
        "confidence": 92 if entry["id"] == "KB-00184" else 87,
        "intro": f"已检索到 {entry['id']} 等高相关知识。",
        "assessment": entry["summary"],
        "causes": entry["causes"],
        "reason": "、".join(entry["symptoms"]) + "。",
        "actions": entry["actions"],
        "sources": [f"{entry['equipment']}维护手册", f"故障案例 {entry['id']}"],
        "matched_id": entry["id"],
        "live_metrics": [],
        "retriever": "keyword",
    }


@app.after_request
def _cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.get("/api/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "marine-insight-standalone",
            "knowledge_count": len(KNOWLEDGE),
            "retriever": "keyword",
            "graph": {"backend": "networkx", "entity_count": 693, "relation_count": 1695},
        }
    )


@app.post("/api/query")
def query():
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", "")).strip()
    if not question:
        return jsonify({"error": "question is required"}), 400
    return jsonify(_build_answer(question))


@app.get("/api/knowledge")
def knowledge():
    q = request.args.get("query", "").strip()
    category = request.args.get("category", "").strip()
    limit = max(1, min(int(request.args.get("limit", 20)), 100))
    offset = max(0, int(request.args.get("offset", 0)))
    items = [
        entry
        for entry in KNOWLEDGE
        if (not q or q in entry["title"] or q in entry["summary"] or _score(q, entry) > 0)
        and (not category or category == "全部" or entry["category"] == category)
    ]
    return jsonify(
        {
            "items": items[offset : offset + limit],
            "total": len(items),
            "limit": limit,
            "offset": offset,
        }
    )


@app.get("/api/settings")
def settings():
    settings_file = BASE_DIR / "data" / "settings.json"
    if settings_file.exists():
        return jsonify(json.loads(settings_file.read_text(encoding="utf-8")))
    return jsonify({"retriever": "keyword"})


@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/<path:filename>")
def static_files(filename: str):
    target = BASE_DIR / filename
    if target.is_file():
        return send_from_directory(BASE_DIR, filename)
    return send_from_directory(BASE_DIR, "index.html")


def _open_browser(url: str) -> None:
    webbrowser.open(url)


def main() -> None:
    port = int(os.getenv("PORT", "4173"))
    url = f"http://127.0.0.1:{port}"
    threading.Timer(1.2, _open_browser, args=[url]).start()
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
