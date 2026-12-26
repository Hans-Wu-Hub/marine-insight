"""生成提交材料：故障案例实体关系标注 + 知识图谱导出。"""

from __future__ import annotations

import json
from pathlib import Path

from backend.knowledge_data import KNOWLEDGE
from backend.ontology import export_graph, ontology_schema, statistics

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def _core_annotations() -> list[dict]:
    annotations = {
        "KB-00184": {
            "entities": [
                {"id": "E1", "text": "主机滑油压力", "label": "FaultPhenomenon"},
                {"id": "E2", "text": "滑油温度", "label": "FaultPhenomenon"},
                {"id": "E3", "text": "滑油泵", "label": "Component"},
                {"id": "E4", "text": "吸油滤器", "label": "Component"},
                {"id": "E5", "text": "调压阀", "label": "Component"},
            ],
            "relations": [
                {"source": "E3", "relation": "可能导致", "target": "E1"},
                {"source": "E4", "relation": "可能导致", "target": "E1"},
                {"source": "E5", "relation": "可能导致", "target": "E1"},
                {"source": "E3", "relation": "伴随", "target": "E2"},
            ],
        },
        "KB-00217": {
            "entities": [
                {"id": "E1", "text": "排气温度", "label": "FaultPhenomenon"},
                {"id": "E2", "text": "喷油器", "label": "Component"},
                {"id": "E3", "text": "排气阀", "label": "Component"},
                {"id": "E4", "text": "增压器", "label": "Component"},
            ],
            "relations": [
                {"source": "E2", "relation": "可能导致", "target": "E1"},
                {"source": "E3", "relation": "可能导致", "target": "E1"},
                {"source": "E4", "relation": "可能导致", "target": "E1"},
            ],
        },
        "KB-00306": {
            "entities": [
                {"id": "E1", "text": "液压压力波动", "label": "FaultPhenomenon"},
                {"id": "E2", "text": "液压油", "label": "Component"},
                {"id": "E3", "text": "伺服阀", "label": "Component"},
                {"id": "E4", "text": "蓄能器", "label": "Component"},
            ],
            "relations": [
                {"source": "E2", "relation": "可能导致", "target": "E1"},
                {"source": "E3", "relation": "可能导致", "target": "E1"},
                {"source": "E4", "relation": "可能导致", "target": "E1"},
            ],
        },
        "KB-00412": {
            "entities": [
                {"id": "E1", "text": "海水流量不足", "label": "FaultPhenomenon"},
                {"id": "E2", "text": "海水滤器", "label": "Component"},
                {"id": "E3", "text": "海水泵叶轮", "label": "Component"},
                {"id": "E4", "text": "吸入管路", "label": "Component"},
            ],
            "relations": [
                {"source": "E2", "relation": "可能导致", "target": "E1"},
                {"source": "E3", "relation": "可能导致", "target": "E1"},
                {"source": "E4", "relation": "可能导致", "target": "E1"},
            ],
        },
        "KB-00538": {
            "entities": [
                {"id": "E1", "text": "增压器振动", "label": "FaultPhenomenon"},
                {"id": "E2", "text": "压气机叶轮", "label": "Component"},
                {"id": "E3", "text": "进气滤网", "label": "Component"},
                {"id": "E4", "text": "废气旁通阀", "label": "Component"},
            ],
            "relations": [
                {"source": "E2", "relation": "可能导致", "target": "E1"},
                {"source": "E3", "relation": "可能导致", "target": "E1"},
                {"source": "E4", "relation": "可能导致", "target": "E1"},
            ],
        },
    }
    cases = []
    for entry in KNOWLEDGE:
        if entry["id"] not in annotations:
            continue
        cases.append(
            {
                "case_id": entry["id"],
                "title": entry["title"],
                "text": entry["summary"],
                "entities": annotations[entry["id"]]["entities"],
                "relations": annotations[entry["id"]]["relations"],
            }
        )
    return cases


def _graph_export() -> dict:
    nodes = {}
    links = []
    for entry in KNOWLEDGE:
        equipment, component, fault_mode, _ = entry["relation"]
        for node_id, label, name in [
            (entry["id"], "Knowledge", entry["title"]),
            (equipment, "Equipment", equipment),
            (component, "Component", component),
            (fault_mode, "FaultMode", fault_mode),
        ]:
            nodes.setdefault(node_id, {"id": node_id, "label": label, "name": name})
        links.extend(
            [
                {"source": entry["id"], "target": equipment, "relation": "BELONGS_TO"},
                {"source": entry["id"], "target": component, "relation": "INVOLVES"},
                {"source": component, "target": fault_mode, "relation": "HAS_FAULT_MODE"},
            ]
        )
    return {"nodes": list(nodes.values()), "links": links}


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    annotations = _core_annotations()
    graph = export_graph()
    (DATA_DIR / "fault_cases_annotated.json").write_text(
        json.dumps(
            {"schema": "实体关系标注", "cases": annotations},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (DATA_DIR / "knowledge_graph.json").write_text(
        json.dumps(graph, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (DATA_DIR / "ontology_schema.json").write_text(
        json.dumps(ontology_schema(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (DATA_DIR / "knowledge_units.jsonl").write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in KNOWLEDGE),
        encoding="utf-8",
    )
    print(f"annotated_cases={len(annotations)}")
    print(f"graph_nodes={len(graph['nodes'])} graph_links={len(graph['links'])}")
    print(json.dumps(statistics(), ensure_ascii=False))


if __name__ == "__main__":
    main()
