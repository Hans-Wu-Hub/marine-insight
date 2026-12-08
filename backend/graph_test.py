"""Neo4j 知识图谱连通性测试。需在 Neo4j 服务就绪后运行。"""

from __future__ import annotations

import os

os.environ.setdefault("NEO4J_URI", "bolt://localhost:7687")
os.environ.setdefault("NEO4J_USER", "neo4j")
os.environ.setdefault("NEO4J_PASSWORD", "password")

from .graph_store import GraphStore  # noqa: E402


def run() -> dict:
    store = GraphStore()
    stats = store.stats()
    assert stats["backend"] == "neo4j"
    assert stats["entity_count"] >= 500
    assert stats["relation_count"] >= 80
    return stats


if __name__ == "__main__":
    print(run())
