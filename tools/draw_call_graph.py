"""生成Java后端与原前端之间的源代码调用关系图。"""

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
    "原前端": "#dbeafe",
    "Spring Web": "#ccfbf1",
    "Java RAG流程": "#d1fae5",
    "Java推理引擎": "#fef3c7",
    "Java图谱数据": "#ede9fe",
    "Java测试": "#fee2e2",
}

POSITIONS = {
    "app.js": (0.0, 5.2),
    "StaticController": (1.4, 5.7),
    "ApiController": (1.5, 4.5),
    "SettingsService": (3.0, 5.1),
    "QaService": (3.1, 3.9),
    "RetrieverService": (4.8, 4.5),
    "KeywordRetriever": (4.8, 5.6),
    "LocalLlamaService": (4.8, 3.1),
    "OnnxEmbeddingService": (6.3, 4.5),
    "BertTokenizer": (7.8, 5.1),
    "SensorService": (4.9, 1.8),
    "UciNavalService": (6.3, 1.3),
    "OntologyService": (4.8, 0.2),
    "GraphDatabaseService": (3.1, 0.6),
    "KnowledgeRepository": (6.5, 0.0),
    "JavaBackendIntegrationTest": (1.5, 2.2),
}

EDGES = [
    ("app.js", "StaticController"), ("app.js", "ApiController"),
    ("ApiController", "QaService"), ("ApiController", "OntologyService"),
    ("ApiController", "GraphDatabaseService"), ("ApiController", "SensorService"),
    ("ApiController", "SettingsService"), ("ApiController", "LocalLlamaService"),
    ("ApiController", "OnnxEmbeddingService"),
    ("QaService", "RetrieverService"), ("QaService", "SensorService"),
    ("QaService", "LocalLlamaService"),
    ("RetrieverService", "KeywordRetriever"), ("RetrieverService", "OnnxEmbeddingService"),
    ("RetrieverService", "OntologyService"), ("OnnxEmbeddingService", "BertTokenizer"),
    ("OntologyService", "KnowledgeRepository"), ("OnnxEmbeddingService", "KnowledgeRepository"),
    ("LocalLlamaService", "KnowledgeRepository"), ("SensorService", "UciNavalService"),
    ("GraphDatabaseService", "OntologyService"), ("JavaBackendIntegrationTest", "ApiController"),
]


def color(node: str) -> str:
    if node == "app.js": return GROUPS["原前端"]
    if node in {"StaticController", "ApiController", "SettingsService"}: return GROUPS["Spring Web"]
    if node in {"QaService", "RetrieverService", "KeywordRetriever"}: return GROUPS["Java RAG流程"]
    if node in {"LocalLlamaService", "OnnxEmbeddingService", "BertTokenizer"}: return GROUPS["Java推理引擎"]
    if node in {"SensorService", "UciNavalService", "OntologyService", "GraphDatabaseService", "KnowledgeRepository"}: return GROUPS["Java图谱数据"]
    return GROUPS["Java测试"]


def main() -> None:
    graph = nx.DiGraph()
    graph.add_nodes_from(POSITIONS)
    graph.add_edges_from(EDGES)
    fig, ax = plt.subplots(figsize=(17, 10))
    fig.patch.set_facecolor("white")
    nx.draw_networkx_edges(graph, POSITIONS, ax=ax, edge_color="#64748b", arrows=True, arrowsize=17,
                           width=1.4, connectionstyle="arc3,rad=0.055", node_size=8800)
    nx.draw_networkx_nodes(graph, POSITIONS, ax=ax, node_color=[color(n) for n in graph.nodes],
                           edgecolors="#334155", linewidths=1.0, node_size=8800)
    nx.draw_networkx_labels(graph, POSITIONS, ax=ax, font_size=7.6,
                            font_family="Arial", font_color="#0f172a")
    ax.set_title("船擎智检Java后端与前端调用关系图", fontfamily="Microsoft YaHei", fontsize=22, pad=18, color="#111827")
    ax.text(0.5, -0.055,
            "原前端保持不变 → Spring Boot REST → Java三路RAG（ONNX向量 + llama.cpp GGUF + 图谱结构）→ 证据回填",
            transform=ax.transAxes, ha="center", va="top", fontsize=11, fontfamily="Microsoft YaHei", color="#64748b")
    ax.legend(handles=[Patch(facecolor=v, edgecolor="#334155", label=k) for k, v in GROUPS.items()],
              loc="lower left", ncol=3, frameon=False, prop={"family": "Microsoft YaHei", "size": 9})
    ax.set_xlim(-0.8, 8.8)
    ax.set_ylim(-0.75, 6.15)
    ax.axis("off")
    plt.tight_layout()
    fig.savefig(OUTPUT, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"saved: {OUTPUT}")


if __name__ == "__main__":
    main()
