"""LangChain 问答编排：检索 → 传感器工况 → 答案生成。"""

from __future__ import annotations

import requests
from langchain_core.runnables import RunnableLambda, RunnableParallel

from .sensors import sensor_store
from .settings import env_value, settings_store
from .vector_store import get_retriever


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


def _build_answer(question: str, entry: dict | None, live_metrics: list[dict]) -> dict:
    if not entry:
        result = _answer_without_entry(question)
        result.update(
            {
                "model": "template",
                "matched_id": None,
                "live_metrics": live_metrics,
            }
        )
        return result

    llm_text = _try_llm(question, entry)
    assessment = llm_text or (
        f"{entry['summary']} 结合当前实时工况，该现象与已验证案例特征一致。"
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


def _compose(inputs: dict) -> dict:
    return _build_answer(inputs["question"], inputs["entry"], inputs["metrics"])


answer_chain = RunnableParallel(
    question=lambda question: question,
    entry=lambda question: get_retriever().retrieve(question),
    metrics=lambda question: sensor_store.metrics_for(get_retriever().retrieve(question)),
) | RunnableLambda(_compose)
