"""船舶故障知识本体与规范化图谱构建。

本体把一条故障知识拆成可查询的语义节点，避免把完整描述都塞进单一
Knowledge 节点。交付物中的 Neo4j 和内存图使用同一套节点、关系定义。
"""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
import hashlib
import re

from .knowledge_data import KNOWLEDGE


ENTITY_TYPES = {
    "Equipment": {"name": "设备系统", "description": "发生故障的船舶关键装备或系统"},
    "Component": {"name": "零部件", "description": "设备系统的组成部件或监测元件"},
    "FaultPhenomenon": {"name": "故障现象", "description": "可观察的参数偏差、报警或异常状态"},
    "FaultCause": {"name": "故障原因", "description": "可能导致故障现象的失效模式或诱因"},
    "RepairStep": {"name": "维修步骤", "description": "经过整理的检查、隔离、修理或验证步骤"},
    "Precaution": {"name": "注意事项", "description": "作业前、作业中和恢复运行时的安全要求"},
}

RELATION_TYPES = {
    "HAS_COMPONENT": {"name": "包含部件", "domain": "Equipment", "range": "Component"},
    "OCCURS_ON": {"name": "发生于", "domain": "FaultPhenomenon", "range": "Component"},
    "CAUSES": {"name": "导致", "domain": "FaultCause", "range": "FaultPhenomenon"},
    "SOLUTION_FOR": {"name": "解决方案", "domain": "RepairStep", "range": "FaultPhenomenon"},
    "HAS_PRECAUTION": {"name": "安全注意", "domain": "FaultPhenomenon", "range": "Precaution"},
}

CATEGORY_PRECAUTIONS = {
    "动力系统": [
        "检修前执行上锁挂牌，确认主机已停机、盘车机已脱开并防止误启动。",
        "涉及高温、高压滑油或燃油管路时，先泄压并等待部件冷却至允许温度。",
        "调整或复位保护装置后，按规程盘车、试运转并记录压力、温度和振动。",
    ],
    "操纵系统": [
        "检修舵机液压系统前先泄压并可靠锁定舵叶，防止舵叶受流作用摆动伤人。",
        "拆装液压管路和阀件时保持清洁，防止空气进入系统或杂质污染液压油。",
        "恢复运行后先进行低负荷试舵，确认无渗漏、压力稳定且舵角反馈一致。",
    ],
    "辅助设备": [
        "隔离故障设备并挂设警示牌，确认备用泵、备用滤器或旁通管路处于可用状态。",
        "拆检前排空或隔离介质并防止舱室进水、滑油泄漏和高温介质喷溅。",
        "作业结束后恢复阀门与联锁状态，观察运行参数并填写检修记录。",
    ],
    "增压系统": [
        "检查增压器前必须停机并等待转子完全惰转，严禁在高速旋转时靠近壳体。",
        "确认润滑油供应和进排气隔离状态，防止高温气体或高速碎屑伤人。",
        "复装后先检查润滑油压力和有无异常声响，再逐步升负荷观察振动与温度。",
    ],
    "冷却系统": [
        "拆检前隔离海水侧与机舱电器设备，做好接水措施，防止海水泄漏造成短路。",
        "切换备用滤器或泵组时缓慢操作阀门，避免管路发生水击。",
        "复装后检查气密性、流量和压差，确认无泄漏后再恢复自动控制。",
    ],
    "电气系统": [
        "严格执行上锁挂牌、停电验电和绝缘防护，禁止带电拆接线或更换保护元件。",
        "使用经校验的绝缘电阻表和万用表，作业前核对量程、极性和接地状态。",
        "恢复送电前确认绝缘、接地、防护罩和短路保护装置完好，并办理送电确认。",
    ],
}


def _id(prefix: str, name: str) -> str:
    digest = hashlib.sha1(name.encode("utf-8")).hexdigest()[:12]
    return f"{prefix}-{digest}"


def _components(entry: dict) -> list[str]:
    names = [entry["relation"][1]]
    # 五条核心案例的 relation 后两项是额外零部件；扩展条目的是故障标签和处置预案。
    if entry.get("id") in {"KB-00184", "KB-00217", "KB-00306", "KB-00412", "KB-00538"}:
        names.extend(
            item for item in entry["relation"][2:]
            if item not in {"处置预案", "故障模式", "密封", "压力", "温度", "振动", "流量"}
        )
    return list(dict.fromkeys(names))


@lru_cache(maxsize=1)
def build_ontology() -> dict:
    """构建规范化图谱并缓存。返回普通 dict/list，便于导出和序列化。"""
    nodes: dict[str, dict] = {}
    links: dict[tuple[str, str, str], dict] = {}
    by_entry: dict[str, dict] = {}

    def add_node(node_id: str, node_type: str, name: str, **properties) -> str:
        if node_id not in nodes:
            nodes[node_id] = {
                "id": node_id,
                "label": node_type,
                "type": node_type,
                "type_name": ENTITY_TYPES[node_type]["name"],
                "name": name,
                **properties,
            }
        return node_id

    def add_link(source: str, target: str, relation: str) -> None:
        key = (source, target, relation)
        if key not in links:
            links[key] = {
                "source": source,
                "target": target,
                "relation": relation,
                "relation_name": RELATION_TYPES[relation]["name"],
            }

    precaution_ids: dict[str, str] = {}
    for category, statements in CATEGORY_PRECAUTIONS.items():
        for statement in statements:
            precaution_ids[statement] = add_node(
                _id("PRE", statement),
                "Precaution",
                statement,
                category=category,
            )

    for entry in KNOWLEDGE:
        equipment = entry["equipment"]
        equipment_id = add_node(_id("EQU", equipment), "Equipment", equipment)
        components = _components(entry)
        component_ids = [
            add_node(_id("CMP", name), "Component", name, equipment=equipment)
            for name in components
        ]
        for component_id in component_ids:
            add_link(equipment_id, component_id, "HAS_COMPONENT")

        phenomenon_id = add_node(
            _id("PHE", entry["id"]),
            "FaultPhenomenon",
            entry["title"],
            knowledge_id=entry["id"],
            equipment=equipment,
            category=entry["category"],
            summary=entry.get("summary", ""),
            source=entry.get("source", ""),
        )
        for component_id in component_ids:
            add_link(phenomenon_id, component_id, "OCCURS_ON")

        cause_ids = []
        for cause in entry.get("causes", []):
            cause_id = add_node(_id("CAU", cause["label"]), "FaultCause", cause["label"])
            add_link(cause_id, phenomenon_id, "CAUSES")
            cause_ids.append(cause_id)

        step_ids = []
        for action in entry.get("actions", []):
            step_id = add_node(_id("STP", action), "RepairStep", action)
            add_link(step_id, phenomenon_id, "SOLUTION_FOR")
            step_ids.append(step_id)

        caution_ids = [
            precaution_ids[text]
            for text in CATEGORY_PRECAUTIONS.get(entry["category"], CATEGORY_PRECAUTIONS["辅助设备"])
        ]
        for precaution_id in caution_ids:
            add_link(phenomenon_id, precaution_id, "HAS_PRECAUTION")

        by_entry[entry["id"]] = {
            "phenomenon": phenomenon_id,
            "equipment": equipment_id,
            "components": component_ids,
            "causes": cause_ids,
            "steps": step_ids,
            "precautions": caution_ids,
        }

    return {
        "nodes": list(nodes.values()),
        "links": list(links.values()),
        "by_entry": by_entry,
    }


def ontology_schema() -> dict:
    return {
        "version": "1.0",
        "namespace": "https://marine-insight.local/ontology#",
        "entities": ENTITY_TYPES,
        "relations": RELATION_TYPES,
        "naming_rules": {
            "equipment": "使用船级社和设备手册中的通用系统名称，如“主机系统”“电气系统”。",
            "component": "采用“上级设备＋零部件”的完整名称，避免使用简称和同义词。",
            "fault_phenomenon": "采用“对象＋可观测异常”的表述，不把推测原因写入现象名称。",
            "fault_cause": "采用“部件或因素＋失效方式”的短语，一个原因只描述一种失效机制。",
            "repair_step": "使用可执行的动宾结构，必要时写明阈值、确认条件和复验要求。",
            "precaution": "使用“条件＋禁止行为/必需防护”的句式，说明作业风险与防护措施。",
        },
    }


def statistics() -> dict:
    graph = build_ontology()
    nodes = graph["nodes"]
    links = graph["links"]
    return {
        "entity_count": len(nodes),
        "relation_count": len(links),
        "entity_types": dict(sorted(Counter(node["type"] for node in nodes).items())),
        "relation_types": dict(sorted(Counter(link["relation"] for link in links).items())),
    }


def subgraph_for_entry(entry_id: str) -> dict:
    graph = build_ontology()
    ids = graph["by_entry"].get(entry_id)
    if not ids:
        return {"focus": None, "nodes": [], "links": []}
    selected = {
        ids["phenomenon"],
        ids["equipment"],
        *ids["components"],
        *ids["causes"],
        *ids["steps"],
        *ids["precautions"],
    }
    node_index = {node["id"]: node for node in graph["nodes"] if node["id"] in selected}
    links = [
        link for link in graph["links"]
        if link["source"] in selected and link["target"] in selected
    ]
    return {
        "focus": ids["phenomenon"],
        "nodes": list(node_index.values()),
        "links": links,
    }


def _normalize_query(text: str) -> str:
    return re.sub(r"[^0-9a-zA-Z\u4e00-\u9fff]+", "", str(text).lower())


def _phrase_similarity(query: str, phrase: str) -> float:
    """术语包含关系与字符二元组重叠，用于结构化图路径的轻量召回。"""
    phrase = _normalize_query(phrase)
    if not query or not phrase:
        return 0.0
    if phrase in query or query in phrase:
        return 1.0
    if len(query) < 2 or len(phrase) < 2:
        return 0.0
    query_grams = {query[index:index + 2] for index in range(len(query) - 1)}
    phrase_grams = {phrase[index:index + 2] for index in range(len(phrase) - 1)}
    if not query_grams or not phrase_grams:
        return 0.0
    return len(query_grams & phrase_grams) / min(len(query_grams), len(phrase_grams))


@lru_cache(maxsize=1)
def _retrieval_profiles() -> dict:
    """从本体实例生成检索画像：设备、部件、原因、维修步骤与注意事项。"""
    graph = build_ontology()
    nodes = {node["id"]: node for node in graph["nodes"]}
    profiles = {}
    for entry_id, ids in graph["by_entry"].items():
        profiles[entry_id] = {
            "phenomenon": nodes[ids["phenomenon"]]["name"],
            "equipment": nodes[ids["equipment"]]["name"],
            "components": [nodes[node_id]["name"] for node_id in ids["components"]],
            "causes": [nodes[node_id]["name"] for node_id in ids["causes"]],
            "steps": [nodes[node_id]["name"] for node_id in ids["steps"]],
            "precautions": [nodes[node_id]["name"] for node_id in ids["precautions"]],
        }
    return profiles


def retrieval_scores(query: str) -> dict[str, float]:
    """返回知识编号到 0..1 图结构匹配分的映射。

    分数由现象、设备、部件、故障原因和维修步骤等图谱实体名称计算，
    不读取语义向量；调用方可将它与关键词、语义分融合。
    """
    normalized = _normalize_query(query)
    if not normalized:
        return {}
    raw: dict[str, float] = {}
    for entry_id, profile in _retrieval_profiles().items():
        score = 0.0
        title_match = _phrase_similarity(normalized, profile["phenomenon"])
        if title_match >= 1.0:
            score += 8.0
        elif title_match >= 0.45:
            score += title_match * 3.5
        if profile["equipment"] in normalized:
            score += 1.5
        for component in profile["components"]:
            if component in normalized:
                score += min(4.5, 1.2 + len(component) * 0.25)
            else:
                similarity = _phrase_similarity(normalized, component)
                if similarity >= 0.7:
                    score += similarity * 1.2
        for cause in profile["causes"]:
            similarity = _phrase_similarity(normalized, cause)
            if similarity >= 0.75:
                score += similarity * 3.0
        for step in profile["steps"]:
            if len(step) >= 4 and step in normalized:
                score += 1.0
        if score > 0:
            raw[entry_id] = score
    if not raw:
        return {}
    maximum = max(raw.values())
    return {entry_id: score / maximum for entry_id, score in raw.items()}


def export_graph() -> dict:
    graph = build_ontology()
    return {
        "schema": "船擎智检故障知识本体 v1.0",
        "nodes": graph["nodes"],
        "links": graph["links"],
        "statistics": statistics(),
    }


if __name__ == "__main__":
    print(statistics())
