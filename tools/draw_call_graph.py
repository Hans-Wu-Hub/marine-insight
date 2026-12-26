"""根据当前模块依赖生成源代码调用关系图。"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import networkx as nx


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "源代码调用关系图.png"

GROUPS = {
    "前端": "#dbeafe",
    "入口与工具": "#e5e7eb",
    "问答编排": "#d1fae5",
    "检索与模型": "#fef3c7",
    "图谱与知识": "#ede9fe",
}

POSITIONS = {
    "app.js": (0.0, 4.5),
    "app.py": (1.6, 4.8),
    "standalone_min.py": (0.0, 3.2),
    "qa_chain.py": (3.3, 4.8),
    "graph_store.py": (3.3, 2.9),
    "ontology.py": (3.3, 1.4),
    "knowledge_data.py": (6.0, 2.0),
    "local_llm.py": (5.0, 5.4),
    "vector_store.py": (5.0, 4.2),
    "sensors.py": (5.0, 3.0),
    "settings.py": (5.0, 1.7),
    "retrieval.py": (6.0, 3.4),
    "evaluate.py": (0.0, 1.4),
    "build_artifacts.py": (0.0, 0.1),
}

EDGES = [
    ("app.js", "app.py"),
    ("app.js", "standalone_min.py"),
    ("app.py", "qa_chain.py"),
    ("app.py", "graph_store.py"),
    ("app.py", "ontology.py"),
    ("app.py", "local_llm.py"),
    ("standalone_min.py", "knowledge_data.py"),
    ("standalone_min.py", "ontology.py"),
    ("standalone_min.py", "retrieval.py"),
    ("qa_chain.py", "vector_store.py"),
    ("qa_chain.py", "sensors.py"),
    ("qa_chain.py", "settings.py"),
    ("qa_chain.py", "local_llm.py"),
    ("vector_store.py", "knowledge_data.py"),
    ("vector_store.py", "retrieval.py"),
    ("vector_store.py", "settings.py"),
    ("vector_store.py", "ontology.py"),
    ("graph_store.py", "ontology.py"),
    ("ontology.py", "knowledge_data.py"),
    ("sensors.py", "settings.py"),
    ("evaluate.py", "app.py"),
    ("evaluate.py", "vector_store.py"),
    ("build_artifacts.py", "ontology.py"),
    ("build_artifacts.py", "knowledge_data.py"),
]


def _color(node: str) -> str:
    if node == "app.js":
        return GROUPS["前端"]
    if node in {"app.py", "standalone_min.py", "evaluate.py", "build_artifacts.py"}:
        return GROUPS["入口与工具"]
    if node == "qa_chain.py":
        return GROUPS["问答编排"]
    if node in {"local_llm.py", "vector_store.py", "retrieval.py", "sensors.py", "settings.py"}:
        return GROUPS["检索与模型"]
    return GROUPS["图谱与知识"]


def main() -> None:
    graph = nx.DiGraph()
    graph.add_nodes_from(POSITIONS)
    graph.add_edges_from(EDGES)
    colors = [_color(node) for node in graph.nodes]
    fig, ax = plt.subplots(figsize=(16, 10))
    fig.patch.set_facecolor("white")
    nx.draw_networkx_edges(
        graph,
        POSITIONS,
        ax=ax,
        edge_color="#64748b",
        arrows=True,
        arrowsize=17,
        width=1.35,
        connectionstyle="arc3,rad=0.055",
        node_size=6400,
    )
    nx.draw_networkx_nodes(
        graph,
        POSITIONS,
        ax=ax,
        node_color=colors,
        edgecolors="#334155",
        linewidths=1.0,
        node_size=6400,
    )
    nx.draw_networkx_labels(
        graph,
        POSITIONS,
        ax=ax,
        font_size=9.0,
        font_family="Microsoft YaHei",
        font_color="#0f172a",
    )
    ax.set_title("船擎智检源代码调用关系图", fontfamily="Microsoft YaHei", fontsize=22, pad=20, color="#111827")
    ax.text(
        0.5,
        -0.06,
        "箭头 A → B 表示 A 导入、调用或编排 B；图谱与检索模块共同参与完整版问答链路",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=11,
        fontfamily="Microsoft YaHei",
        color="#64748b",
    )
    ax.legend(
        handles=[Patch(facecolor=color, edgecolor="#334155", label=label) for label, color in GROUPS.items()],
        loc="lower right",
        ncol=3,
        frameon=False,
        prop={"family": "Microsoft YaHei", "size": 10},
    )
    ax.set_xlim(-0.8, 6.9)
    ax.set_ylim(-0.45, 5.95)
    ax.axis("off")
    plt.tight_layout()
    fig.savefig(OUTPUT, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"saved: {OUTPUT}")


if __name__ == "__main__":
    main()
