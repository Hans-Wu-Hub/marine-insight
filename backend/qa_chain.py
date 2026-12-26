"""LangChain 问答编排：混合检索 → 工况关联 → 本地模型生成 → 证据回填。"""

from __future__ import annotations

import requests
from langchain_core.runnables import RunnableLambda

from .local_llm import generate_local_diagnosis, local_llm_info
from .sensors import sensor_store
from .settings import env_value, settings_store
from .vector_store import get_retriever


def _answer_without_entry(question: str) -> dict:
    return {
        "title": "故障信息不足，需要补充设备工况",
        "confidence": 58,
        "intro": "当前问题未匹配到可靠的知识条目，暂时不能形成诊断结论。",
        "assessment": "请补充设备名称、当前工况、关键参数及报警出现时间，以便缩小排查范围。",
        "causes": [
            {"label": "设备与工况信息缺失", "percent": 46},
            {"label": "故障现象描述不完整", "percent": 32},
            {"label": "实时数据尚未关联", "percent": 22},
        ],
        "reason": "问题与知识库条目的关键词和语义匹配度均低于检索阈值。",
        "actions": [
            "补充设备名称、型号和当前负荷。",
            "记录关键压力、温度、振动或流量参数。",
            "说明报警首次出现时间及是否伴随异常噪声。",
        ],
        "sources": ["检索阈值说明", "系统使用指南"],
        "matched_id": None,
    }


def _try_remote_llm(question: str, entry: dict) -> dict | None:
    base_url = env_value("MARINE_LLM_BASE_URL", settings_store.get("llm_base_url", "")).rstrip("/")
    api_key = env_value("MARINE_LLM_API_KEY", settings_store.get("llm_api_key", ""))
    if not base_url or not api_key:
        return None
    model = env_value("MARINE_LLM_MODEL", settings_store.get("llm_model", "gpt-4o-mini"))
    context = (
        f"现象：{entry['title']}。{entry.get('summary', '')}"
        f"可能原因：{'；'.join(item['label'] for item in entry.get('causes', []))}。"
        f"处置步骤：{'；'.join(entry.get('actions', []))}"
    )
    try:
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "你是船舶装备故障诊断专家，只能依据给定知识回答。"},
                    {
                        "role": "user",
                        "content": (
                            f"知识：{context}\n问题：{question}\n"
                            "请用一句不超过50个汉字的话概括诊断结论，只输出这句话。"
                        ),
                    },
                ],
                "temperature": 0.2,
                "max_tokens": 90,
            },
            timeout=6,
        )
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"].strip()
        return {"text": text, "model": model, "provider": "remote", "latency_ms": None, "cached": False} if text else None
    except (requests.RequestException, KeyError, IndexError, ValueError):
        return None


def _generate_assessment(question: str, entry: dict) -> dict:
    """优先使用已配置的远端兼容接口；默认使用随项目离线运行的 0.5B 模型。"""
    remote = _try_remote_llm(question, entry)
    if remote:
        return remote
    local = generate_local_diagnosis(question, entry)
    if local:
        return local
    return {
        "text": f"{entry['summary']}",
        "model": "grounded-template-fallback",
        "provider": "template",
        "latency_ms": None,
        "cached": False,
    }


def _build_answer(
    question: str,
    entry: dict | None,
    live_metrics: list[dict],
    retrieved: list[dict],
) -> dict:
    retriever_name = get_retriever().name
    evidence = [
        {
            "id": item["entry"]["id"],
            "title": item["entry"]["title"],
            "score": round(item["score"], 4),
            "semantic_score": round(item["semantic_score"], 4),
            "keyword_score": round(item["keyword_score"], 2),
            "graph_score": round(item.get("graph_score", 0.0), 4),
        }
        for item in retrieved
    ]
    if not entry:
        result = _answer_without_entry(question)
        result.update({
            "model": "not-generated",
            "model_provider": "none",
            "retriever": retriever_name,
            "matched_id": None,
            "retrieved": evidence,
            "live_metrics": live_metrics,
        })
        return result

    generated = _generate_assessment(question, entry)
    live_reason = "当前工况：" + "；".join(
        f"{metric['name']} {metric['value']} {metric['unit']}"
        + (f"（阈值 {metric['min']}–{metric['max']} {metric['unit']}）" if "min" in metric else "")
        for metric in live_metrics
    ) if live_metrics else "当前未匹配到可用的实时工况数据。"
    sources = [f"知识条目 {entry['id']}", entry.get("source", "船舶维修知识库")]
    if live_metrics:
        sources.append("船端实时工况")
    return {
        "title": entry["title"],
        "confidence": round(min(0.98, max(0.60, evidence[0]["score"])) * 100) if evidence else 87,
        "intro": f"已检索到 {entry['id']} 等 {len(evidence)} 条相关知识，并结合结构化知识生成诊断建议。",
        "assessment": generated["text"],
        "causes": entry["causes"],
        "reason": (
            f"条目“{entry['title']}”的典型表现为：{'、'.join(entry['symptoms'])}；"
            f"{live_reason}。因果排序来自知识条目中的结构化原因。"
        ),
        "actions": entry["actions"],
        "sources": sources,
        "model": generated["model"],
        "model_provider": generated["provider"],
        "generation_ms": generated.get("latency_ms"),
        "generation_cached": generated.get("cached", False),
        "retriever": retriever_name,
        "retrieval_fusion": "semantic+keyword+knowledge_graph",
        "matched_id": entry["id"],
        "retrieved": evidence,
        "live_metrics": live_metrics,
    }


def _retrieve(question: str) -> dict:
    retriever = get_retriever()
    retrieved = retriever.rank(question, limit=10) if hasattr(retriever, "rank") else []
    entry = retrieved[0]["entry"] if retrieved and retrieved[0].get("matched", False) else None
    return {"question": question, "entry": entry, "retrieved": retrieved, "metrics": sensor_store.metrics_for(entry)}


def _compose(inputs: dict) -> dict:
    return _build_answer(inputs["question"], inputs["entry"], inputs["metrics"], inputs["retrieved"])


answer_chain = RunnableLambda(_retrieve) | RunnableLambda(_compose)


def runtime_info() -> dict:
    return local_llm_info()
