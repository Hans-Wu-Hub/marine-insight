"""故障知识图谱存储：Neo4j 与本地内存图共用规范化本体。"""

from __future__ import annotations

import os

from .ontology import ENTITY_TYPES, RELATION_TYPES, build_ontology, statistics, subgraph_for_entry


class GraphStore:
    def __init__(self) -> None:
        self.uri = os.getenv("NEO4J_URI", "").strip()
        self._ontology = build_ontology()
        if self.uri:
            self.backend = "neo4j"
            self._driver = self._connect()
            self._sync_neo4j()
        else:
            self.backend = "networkx"
            self._graph = self._build_networkx()

    def _connect(self):
        from neo4j import GraphDatabase

        connect_timeout = float(os.getenv("NEO4J_CONNECT_TIMEOUT", "5"))
        return GraphDatabase.driver(
            self.uri,
            auth=(
                os.getenv("NEO4J_USER", "neo4j"),
                os.getenv("NEO4J_PASSWORD", "password"),
            ),
            connection_timeout=connect_timeout,
        )

    def _sync_neo4j(self) -> None:
        """批量写入实体和关系；类型仅取自本体内置白名单。"""
        with self._driver.session() as session:
            for node_type in ENTITY_TYPES:
                session.run(
                    f"CREATE CONSTRAINT {node_type.lower()}_id IF NOT EXISTS "
                    f"FOR (n:{node_type}) REQUIRE n.id IS UNIQUE"
                )
            for node_type in ENTITY_TYPES:
                rows = [
                    {
                        "id": node["id"],
                        "name": node["name"],
                        "properties": {
                            key: value for key, value in node.items()
                            if key not in {"id", "name", "label", "type", "type_name"}
                            and isinstance(value, (str, int, float, bool))
                        },
                    }
                    for node in self._ontology["nodes"] if node["type"] == node_type
                ]
                for offset in range(0, len(rows), 200):
                    session.run(
                        f"UNWIND $rows AS row MERGE (n:{node_type} {{id: row.id}}) "
                        "SET n.name = row.name, n += row.properties",
                        rows=rows[offset:offset + 200],
                    )
            for relation in RELATION_TYPES:
                rows = [
                    {"source": link["source"], "target": link["target"]}
                    for link in self._ontology["links"] if link["relation"] == relation
                ]
                for offset in range(0, len(rows), 500):
                    session.run(
                        "UNWIND $rows AS row "
                        "MATCH (s {id: row.source}) MATCH (t {id: row.target}) "
                        f"MERGE (s)-[:{relation}]->(t)",
                        rows=rows[offset:offset + 500],
                    )

    def _build_networkx(self):
        import networkx as nx

        graph = nx.MultiDiGraph()
        for node in self._ontology["nodes"]:
            properties = {key: value for key, value in node.items() if key != "id"}
            graph.add_node(node["id"], **properties)
        for link in self._ontology["links"]:
            graph.add_edge(
                link["source"],
                link["target"],
                relation=link["relation"],
                relation_name=link["relation_name"],
            )
        return graph

    def stats(self) -> dict:
        if self.backend == "neo4j":
            with self._driver.session() as session:
                nodes = session.run("MATCH (n) RETURN count(n) AS count").single()["count"]
                edges = session.run("MATCH ()-[r]->() RETURN count(r) AS count").single()["count"]
            counts = statistics()
            entity_types = counts["entity_types"]
            relation_types = counts["relation_types"]
        else:
            nodes = self._graph.number_of_nodes()
            edges = self._graph.number_of_edges()
            counts = statistics()
            entity_types = counts["entity_types"]
            relation_types = counts["relation_types"]
        return {
            "backend": self.backend,
            "entity_count": int(nodes),
            "relation_count": int(edges),
            "entity_types": entity_types,
            "relation_types": relation_types,
            "meets_entity_target": nodes >= 500,
            "meets_relation_target": edges >= 80,
        }

    def subgraph(self, entry_id: str) -> dict:
        return subgraph_for_entry(entry_id)


graph_store = GraphStore()
