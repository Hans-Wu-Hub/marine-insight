"""连接 Neo4j、幂等同步本体并导出可复现的数据库验证记录。"""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import time


ROOT = Path(__file__).resolve().parent.parent
DATA_OUTPUT = ROOT / "data" / "neo4j_verification.json"
DOC_OUTPUT = ROOT / "docs" / "Neo4j验证报告.md"


def main() -> None:
    from backend.graph_store import GraphStore

    if not os.getenv("NEO4J_URI"):
        raise SystemExit("请先设置 NEO4J_URI、NEO4J_USER、NEO4J_PASSWORD")
    started = time.perf_counter()
    store = GraphStore()
    sync_seconds = round(time.perf_counter() - started, 3)
    if store.backend != "neo4j":
        raise SystemExit("当前未连接 Neo4j")

    with store._driver.session() as session:
        components = session.run(
            "CALL dbms.components() YIELD name, versions, edition "
            "RETURN name, versions, edition"
        ).data()
        labels = session.run(
            "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS count ORDER BY label"
        ).data()
        relations = session.run(
            "MATCH ()-[r]->() RETURN type(r) AS relation, count(*) AS count ORDER BY relation"
        ).data()
        constraints = session.run(
            "SHOW CONSTRAINTS YIELD name, type, entityType, labelsOrTypes, properties "
            "RETURN name, type, entityType, labelsOrTypes, properties ORDER BY name"
        ).data()
        causal_path = session.run(
            "MATCH (p:FaultPhenomenon {knowledge_id: 'KB-00184'}) "
            "OPTIONAL MATCH (c:FaultCause)-[:CAUSES]->(p) "
            "OPTIONAL MATCH (s:RepairStep)-[:SOLUTION_FOR]->(p) "
            "OPTIONAL MATCH (p)-[:HAS_PRECAUTION]->(a:Precaution) "
            "RETURN p.name AS phenomenon, collect(DISTINCT c.name) AS causes, "
            "collect(DISTINCT s.name) AS steps, collect(DISTINCT a.name) AS precautions"
        ).single().data()
        electrical_path = session.run(
            "MATCH (p:FaultPhenomenon {knowledge_id: 'KB-200010'}) "
            "OPTIONAL MATCH (c:FaultCause)-[:CAUSES]->(p) "
            "OPTIONAL MATCH (s:RepairStep)-[:SOLUTION_FOR]->(p) "
            "OPTIONAL MATCH (p)-[:HAS_PRECAUTION]->(a:Precaution) "
            "RETURN p.name AS phenomenon, collect(DISTINCT c.name) AS causes, "
            "collect(DISTINCT s.name) AS steps, collect(DISTINCT a.name) AS precautions"
        ).single().data()

    stats = store.stats()
    captured_at = datetime.now().astimezone().isoformat(timespec="seconds")
    result = {
        "captured_at": captured_at,
        "neo4j_uri": os.getenv("NEO4J_URI"),
        "components": components,
        "sync_seconds": sync_seconds,
        "statistics": stats,
        "labels": labels,
        "relations": relations,
        "constraints": constraints,
        "sample_engine_path": causal_path,
        "sample_electrical_path": electrical_path,
        "verified": (
            stats["entity_count"] == 1096
            and stats["relation_count"] == 7248
            and len(labels) == 6
            and len(relations) == 5
        ),
    }
    DATA_OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    component = components[0] if components else {}
    versions = ", ".join(component.get("versions", []))
    lines = [
        "# Neo4j 实际运行验证报告",
        "",
        f"- 验证时间：{captured_at}",
        "- 验证方式：Neo4j 官方 neo4j-harness 5.26.2 启动真实图数据库内核，通过 Bolt 127.0.0.1:7687 连接。",
        f"- 数据库组件：{component.get('name', 'Neo4j')} {versions}，{component.get('edition', '')}。",
        f"- 连接地址：{os.getenv('NEO4J_URI')}",
        f"- 首次幂等同步耗时：{sync_seconds:.3f} 秒。",
        "- 同步实现：backend/graph_store.py 中的 GraphStore._sync_neo4j()，实体和关系均来自 backend/ontology.py。",
        "",
        "## 1. 规模核验",
        "",
        "| 指标 | 数据库实际值 | 要求 | 结论 |",
        "| --- | ---: | ---: | --- |",
        f"| 实体节点数 | {stats['entity_count']} | ≥500 | {'通过' if stats['entity_count'] >= 500 else '未通过'} |",
        f"| 去重关系数 | {stats['relation_count']} | ≥80 | {'通过' if stats['relation_count'] >= 80 else '未通过'} |",
        "",
        "## 2. 六类实体实际统计",
        "",
        "| Neo4j 标签 | 数量 |",
        "| --- | ---: |",
        *[f"| {item['label']} | {item['count']} |" for item in labels],
        "",
        "## 3. 五类关系实际统计",
        "",
        "| Neo4j 关系类型 | 数量 |",
        "| --- | ---: |",
        *[f"| {item['relation']} | {item['count']} |" for item in relations],
        "",
        "## 4. 唯一约束",
        "",
        "| 约束名 | 类型 | 实体类型 | 标签 | 属性 |",
        "| --- | --- | --- | --- | --- |",
        *[
            f"| {item['name']} | {item['type']} | {item['entityType']} | {', '.join(item['labelsOrTypes'] or [])} | {', '.join(item['properties'] or [])} |"
            for item in constraints
        ],
        "",
        "## 5. Cypher 查询证据",
        "",
        "查询 KB-00184 的因果与处置子图：",
        "",
        "~~~cypher",
        "MATCH (p:FaultPhenomenon {knowledge_id: 'KB-00184'})",
        "OPTIONAL MATCH (c:FaultCause)-[:CAUSES]->(p)",
        "OPTIONAL MATCH (s:RepairStep)-[:SOLUTION_FOR]->(p)",
        "OPTIONAL MATCH (p)-[:HAS_PRECAUTION]->(a:Precaution)",
        "RETURN p.name, collect(DISTINCT c.name), collect(DISTINCT s.name), collect(DISTINCT a.name)",
        "~~~",
        "",
        f"- 现象：{causal_path['phenomenon']}",
        f"- 原因：{'；'.join(causal_path['causes'])}",
        f"- 维修步骤：{'；'.join(str(item).rstrip('。；') for item in causal_path['steps'])}。",
        f"- 注意事项：{'；'.join(str(item).rstrip('。；') for item in causal_path['precautions'])}。",
        "",
        "电气设备查询 KB-200010：",
        "",
        f"- 现象：{electrical_path['phenomenon']}",
        f"- 原因：{'；'.join(electrical_path['causes'])}",
        f"- 维修步骤：{'；'.join(str(item).rstrip('。；') for item in electrical_path['steps'])}。",
        f"- 注意事项：{'；'.join(str(item).rstrip('。；') for item in electrical_path['precautions'])}。",
        "",
        "## 6. 复现命令",
        "",
        "在 tools/neo4j_harness 执行 mvn -q compile exec:java 启动真实 Neo4j 内核，随后在项目根目录设置 NEO4J_URI、NEO4J_USER、NEO4J_PASSWORD 并运行 python -m tools.verify_neo4j。仓库同时保留 docker-compose graph 配置，普通部署可直接启动 Neo4j 5 服务。",
        "",
    ]
    DOC_OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"saved: {DATA_OUTPUT}")
    print(f"saved: {DOC_OUTPUT}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
