"""轻量级中文关键词检索。演示阶段无需外部依赖，可直接替换为向量检索。"""

from __future__ import annotations

from .knowledge_data import KNOWLEDGE


def _normalize(text: str) -> str:
    return "".join(ch for ch in text.lower() if not ch.isspace())


def _score(query: str, entry: dict) -> int:
    query_norm = _normalize(query)
    score = 0
    for keyword in entry.get("keywords", []):
        keyword_norm = _normalize(keyword)
        if keyword_norm and keyword_norm in query_norm:
            score += 4

    # 标题词命中权重更高
    title = _normalize(entry["title"])
    for token in ("滑油", "排气", "舵机", "海水", "增压", "压力", "温度", "流量", "振动"):
        if token in query_norm and token in title:
            score += 2

    # 组合信号：滑油压力 + 温度升高 → 主机滑油压力故障
    if "滑油" in query_norm and ("温度" in query_norm or "偏高" in query_norm) and entry["id"] == "KB-00184":
        score += 12
    if "舵机" in query_norm and ("波动" in query_norm or "压力" in query_norm) and entry["id"] == "KB-00306":
        score += 10
    if ("冷却" in query_norm or "海水" in query_norm) and ("流量" in query_norm or "下降" in query_norm) and entry["id"] == "KB-00412":
        score += 10
    if ("增压" in query_norm or "喘振" in query_norm or "振动" in query_norm) and entry["id"] == "KB-00538":
        score += 10
    if ("排气" in query_norm or "排温" in query_norm or "排烟" in query_norm) and entry["id"] == "KB-00217":
        score += 10
    return score


def retrieve(query: str) -> dict | None:
    ranked = sorted(
        ((entry, _score(query, entry)) for entry in KNOWLEDGE),
        key=lambda item: item[1],
        reverse=True,
    )
    return ranked[0][0] if ranked[0][1] > 0 else None


def search(query: str = "", category: str = "") -> list[dict]:
    query_norm = _normalize(query)
    results = []
    for entry in KNOWLEDGE:
        if category and category != "全部" and entry["category"] != category:
            continue
        if query_norm:
            haystack = _normalize(entry["title"] + entry["summary"] + "".join(entry["tags"]))
            if query_norm not in haystack and _score(query, entry) == 0:
                continue
        results.append(entry)
    return results
