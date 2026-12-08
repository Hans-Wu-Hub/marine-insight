"""知识图谱存储：优先 Neo4j，未配置时回退到内存 networkx 图。"""

from __future__ import annotations

import os

from .knowledge_data import KNOWLEDGE


class GraphStore:
    def __init__(self) -> None:
        self.uri = os.getenv("NEO4J_URI", "").strip()
        if self.uri:
            self.backend = "neo4j"
            self._driver = self._connect()
            self._sync_neo4j()
        else:
            self.backend = "networkx"
            self._graph = self._build_networkx()

    def _connect(self):
        from neo4j import GraphDatabase

        return GraphDatabase.driver(
            self.uri,
            auth=(
                os.getenv("NEO4J_USER", "neo4j"),
                os.getenv("NEO4J_PASSWORD", "password"),
            ),
        )

    def _sync_neo4j(self) -> None:
        with self._driver.session() as session:
            session.run("CREATE CONSTRAINT knowledge_id IF NOT EXISTS FOR (k:Knowledge) REQUIRE k.id IS UNIQUE")
            session.run("CREATE CONSTRAINT equipment_name IF NOT EXISTS FOR (e:Equipment) REQUIRE e.name IS UNIQUE")
            session.run("CREATE CONSTRAINT component_name IF NOT EXISTS FOR (c:Component) REQUIRE c.name IS UNIQUE")
            session.run("CREATE CONSTRAINT fault_name IF NOT EXISTS FOR (f:FaultMode) REQUIRE f.name IS UNIQUE")
            for entry in KNOWLEDGE:
                equipment, component, fault_mode, _ = entry["relation"]
                session.run(
                    """
                    MERGE (k:Knowledge {id: $id})
                      SET k.title = $title
                    MERGE (e:Equipment {name: $equipment})
                    MERGE (c:Component {name: $component})
                    MERGE (f:FaultMode {name: $fault_mode})
                    MERGE (k)-[:BELONGS_TO]->(e)
                    MERGE (k)-[:INVOLVES]->(c)
                    MERGE (c)-[:HAS_FAULT_MODE]->(f)
                    """,
                    id=entry["id"],
                    title=entry["title"],
                    equipment=equipment,
                    component=component,
                    fault_mode=fault_mode,
                )

    def _build_networkx(self):
        import networkx as nx

        graph = nx.MultiDiGraph()
        for entry in KNOWLEDGE:
            equipment, component, fault_mode, _ = entry["relation"]
            graph.add_node(entry["id"], label="Knowledge", title=entry["title"])
            graph.add_node(equipment, label="Equipment")
            graph.add_node(component, label="Component")
            graph.add_node(fault_mode, label="FaultMode")
            graph.add_edge(entry["id"], equipment, relation="BELONGS_TO")
            graph.add_edge(entry["id"], component, relation="INVOLVES")
            graph.add_edge(component, fault_mode, relation="HAS_FAULT_MODE")
        return graph

    def stats(self) -> dict:
        if self.backend == "neo4j":
            with self._driver.session() as session:
                nodes = session.run("MATCH (n) RETURN count(n) AS count").single()["count"]
                edges = session.run("MATCH ()-[r]->() RETURN count(r) AS count").single()["count"]
        else:
            nodes = self._graph.number_of_nodes()
            edges = self._graph.number_of_edges()
        return {
            "backend": self.backend,
            "entity_count": int(nodes),
            "relation_count": int(edges),
        }

    def subgraph(self, entry_id: str) -> dict:
        entry = next((item for item in KNOWLEDGE if item["id"] == entry_id), None)
        if not entry:
            return {"nodes": [], "links": []}
        equipment, component, fault_mode, _ = entry["relation"]
        return {
            "nodes": [
                {"id": entry_id, "label": "Knowledge", "name": entry["title"]},
                {"id": equipment, "label": "Equipment", "name": equipment},
                {"id": component, "label": "Component", "name": component},
                {"id": fault_mode, "label": "FaultMode", "name": fault_mode},
            ],
            "links": [
                {"source": entry_id, "target": equipment, "relation": "BELONGS_TO"},
                {"source": entry_id, "target": component, "relation": "INVOLVES"},
                {"source": component, "target": fault_mode, "relation": "HAS_FAULT_MODE"},
            ],
        }


graph_store = GraphStore()
