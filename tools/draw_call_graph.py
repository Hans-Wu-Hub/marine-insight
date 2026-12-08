"""生成源代码调用关系图。"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "源代码调用关系图.png"


def main() -> None:
    graph = nx.DiGraph()
    edges = [
        ("Flask app.py", "qa_chain.py"),
        ("qa_chain.py", "vector_store.py"),
        ("qa_chain.py", "sensors.py"),
        ("qa_chain.py", "settings.py"),
        ("app.py", "graph_store.py"),
        ("app.py", "knowledge_data.py"),
        ("graph_store.py", "knowledge_data.py"),
        ("vector_store.py", "knowledge_data.py"),
        ("vector_store.py", "retrieval.py"),
        ("sensors.py", "settings.py"),
        ("frontend app.js", "Flask app.py"),
    ]
    graph.add_edges_from(edges)
    pos = nx.spring_layout(graph, seed=7)
    plt.figure(figsize=(13, 9))
    nx.draw_networkx(
        graph,
        pos,
        with_labels=True,
        node_color="#dff7f2",
        edge_color="#17425c",
        node_size=2800,
        font_family="Microsoft YaHei",
        font_size=10,
        arrows=True,
    )
    plt.title("船擎智检源代码调用关系", fontfamily="Microsoft YaHei", fontsize=16)
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(OUTPUT, dpi=150, bbox_inches="tight")
    print(f"saved: {OUTPUT}")


if __name__ == "__main__":
    main()
