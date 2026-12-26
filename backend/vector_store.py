"""可插拔检索后端。

- ``keyword``：轻量关键词匹配，无第三方依赖。
- ``tfidf``：中文字符 n-gram + TF-IDF 余弦相似度，本地向量检索。
- ``qdrant``：预留 Qdrant 向量库接口，配置 ``QDRANT_URL`` 后可用。
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

from .knowledge_data import KNOWLEDGE
from .ontology import retrieval_scores
from .retrieval import _score, retrieve as keyword_retrieve
from .settings import settings_store

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _document_text(entry: dict) -> str:
    return " ".join(
        [
            entry["title"],
            entry["summary"],
            entry["equipment"],
            " ".join(entry["tags"]),
            " ".join(entry["symptoms"]),
        ]
    )


class KeywordRetriever:
    name = "keyword"

    def rank(self, query: str, limit: int = 5) -> list[dict]:
        scored = [
            {"entry": entry, "score": float(_score(query, entry)), "keyword_score": float(_score(query, entry)), "semantic_score": 0.0, "matched": _score(query, entry) > 0 or (bool(query.strip()) and query.strip() in entry["title"])}
            for entry in KNOWLEDGE
        ]
        scored = [item for item in scored if item["score"] > 0 or (query.strip() and query.strip() in item["entry"]["title"])]
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:limit]

    def retrieve(self, query: str) -> dict | None:
        ranked = self.rank(query, limit=1)
        return ranked[0]["entry"] if ranked else None

    def search(self, query: str = "", category: str = "") -> list[dict]:
        results = []
        for entry in KNOWLEDGE:
            if category and category != "全部" and entry["category"] != category:
                continue
            if query and _score(query, entry) == 0 and query.strip() not in entry["title"]:
                continue
            results.append(entry)
        return results


class TfidfRetriever:
    name = "tfidf"

    def __init__(self) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        self._cosine = cosine_similarity
        self._vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 4),
            min_df=1,
            sublinear_tf=True,
        )
        self._matrix = self._vectorizer.fit_transform(
            [_document_text(entry) for entry in KNOWLEDGE]
        )

    def retrieve(self, query: str) -> dict | None:
        if not query.strip():
            return None
        ranked = self.rank(query, limit=1)
        return ranked[0]["entry"] if ranked and ranked[0]["score"] >= 0.12 else None

    def rank(self, query: str, limit: int = 5) -> list[dict]:
        if not query.strip():
            return []
        query_vec = self._vectorizer.transform([query])
        scores = self._cosine(query_vec, self._matrix)[0]
        ranked = [
            {"entry": entry, "score": float(score), "keyword_score": float(_score(query, entry)), "semantic_score": float(score), "matched": float(score) >= 0.12}
            for entry, score in zip(KNOWLEDGE, scores)
        ]
        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked[:limit]

    def search(self, query: str = "", category: str = "") -> list[dict]:
        scored = []
        if query.strip():
            query_vec = self._vectorizer.transform([query])
            scores = self._cosine(query_vec, self._matrix)[0]
            scored = [
                (entry, float(score))
                for entry, score in zip(KNOWLEDGE, scores)
                if score >= 0.08
            ]
            scored.sort(key=lambda item: item[1], reverse=True)
        else:
            scored = [(entry, 0.0) for entry in KNOWLEDGE]

        results = []
        for entry, _ in scored:
            if category and category != "全部" and entry["category"] != category:
                continue
            results.append(entry)
        return results


class QdrantRetriever:
    """Qdrant 向量检索，支持本地持久化或外部服务。"""

    name = "qdrant"

    def __init__(self) -> None:
        try:
            from qdrant_client import QdrantClient, models
        except ImportError as exc:
            raise RuntimeError("qdrant-client 未安装，请先执行 pip install qdrant-client") from exc
        from sentence_transformers import SentenceTransformer

        url = os.getenv("QDRANT_URL", "").strip()
        if url:
            self._client = QdrantClient(url=url, api_key=os.getenv("QDRANT_API_KEY") or None)
        else:
            self._client = QdrantClient(path=str(DATA_DIR / "qdrant_local"))
        self._models = models
        self._collection = os.getenv("QDRANT_COLLECTION", "marine_knowledge")
        self._model = SentenceTransformer(
            SemanticRetriever._resolve_path(
                os.getenv("MARINE_EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")
            )
        )
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        if hasattr(self._model, "get_embedding_dimension"):
            vector_size = int(self._model.get_embedding_dimension())
        else:
            vector_size = int(self._model.get_sentence_embedding_dimension())
        exists = self._client.collection_exists(self._collection)
        if exists and self._client.get_collection(self._collection).points_count == len(KNOWLEDGE):
            return
        if exists:
            self._client.delete_collection(self._collection)
        self._client.create_collection(
            collection_name=self._collection,
            vectors_config=self._models.VectorParams(
                size=vector_size,
                distance=self._models.Distance.COSINE,
            ),
        )
        docs = [_document_text(entry) for entry in KNOWLEDGE]
        vectors = self._model.encode(docs, normalize_embeddings=True, show_progress_bar=False)
        self._client.upsert(
            collection_name=self._collection,
            points=[
                self._models.PointStruct(
                    id=index,
                    vector=vector.tolist(),
                    payload={"id": entry["id"], "title": entry["title"], "equipment": entry["equipment"]},
                )
                for index, (entry, vector) in enumerate(zip(KNOWLEDGE, vectors))
            ],
        )

    def _search_points(self, query: str, limit: int = 200):
        import numpy as np

        query_vec = self._model.encode(
            [query],
            normalize_embeddings=True,
            show_progress_bar=False,
        )[0]
        keyword_boost = np.array(
            [float(_score(query, entry)) for entry in KNOWLEDGE],
            dtype=float,
        )
        results = self._client.query_points(
            collection_name=self._collection,
            query=query_vec.tolist(),
            limit=limit,
            with_payload=True,
        ).points
        scored = []
        for point in results:
            index = int(point.id)
            score = float(point.score) + keyword_boost[index] * 0.025
            scored.append((KNOWLEDGE[index], score))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored

    def retrieve(self, query: str) -> dict | None:
        if not query.strip():
            return None
        ranked = self.rank(query, limit=1)
        return ranked[0]["entry"] if ranked and ranked[0]["score"] >= 0.32 else None

    def rank(self, query: str, limit: int = 5) -> list[dict]:
        if not query.strip():
            return []
        scored = self._search_points(query, limit=max(30, limit))
        return [
            {
                "entry": entry,
                "score": float(score),
                "semantic_score": float(score) - float(_score(query, entry)) * 0.025,
                "keyword_score": float(_score(query, entry)),
                "matched": float(score) >= 0.32,
            }
            for entry, score in scored[:limit]
        ]

    def search(self, query: str = "", category: str = "") -> list[dict]:
        if query.strip():
            scored = self._search_points(query, limit=len(KNOWLEDGE))
        else:
            scored = [(entry, 0.0) for entry in KNOWLEDGE]
        return [
            entry
            for entry, _ in scored
            if not category or category == "全部" or entry["category"] == category
        ]


class SemanticRetriever:
    """使用本地中文语义模型计算稠密向量并做余弦检索。"""

    name = "hybrid"

    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer

        model_name = os.getenv("MARINE_EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")
        self._model_name = model_name
        self._model = SentenceTransformer(self._resolve_path(model_name))
        self._embeddings = self._load_or_build()

    @staticmethod
    def _resolve_path(model_name: str) -> str:
        configured = os.getenv("MARINE_EMBEDDING_MODEL_PATH", "").strip()
        if configured:
            return configured
        if Path(model_name).exists():
            return model_name
        local_path = SemanticRetriever._find_local_path(model_name)
        if local_path:
            return local_path
        try:
            from modelscope import snapshot_download

            return snapshot_download(model_name)
        except Exception:
            return model_name

    @staticmethod
    def _find_local_path(model_name: str) -> str | None:
        hub_name = model_name.replace("/", "--")
        roots = [
            Path.home() / ".cache" / "modelscope" / "models" / hub_name,
            Path.home() / ".cache" / "huggingface" / "hub" / f"models--{hub_name}",
        ]
        for root in roots:
            if not root.exists():
                continue
            snapshots = root / "snapshots"
            if snapshots.exists():
                children = [child for child in snapshots.iterdir() if child.is_dir()]
                if children:
                    children.sort(key=lambda path: path.stat().st_mtime, reverse=True)
                    for child in children:
                        if (child / "config.json").exists() or (child / "config_sentence_transformers.json").exists():
                            return str(child)
            if (root / "config.json").exists():
                return str(root)
        return None

    def _load_or_build(self):
        import numpy as np

        cache_file = DATA_DIR / f"{self._model_name.replace('/', '__')}_embeddings.npz"
        if cache_file.exists():
            try:
                cached = np.load(cache_file, allow_pickle=False)
                if len(cached["ids"]) == len(KNOWLEDGE):
                    return cached["embeddings"]
            except (OSError, ValueError, KeyError):
                pass

        docs = [_document_text(entry) for entry in KNOWLEDGE]
        embeddings = self._model.encode(
            docs,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            cache_file,
            ids=np.array([entry["id"] for entry in KNOWLEDGE]),
            embeddings=embeddings,
        )
        return embeddings

    def _scores(self, query: str):
        import numpy as np

        query_vec = self._model.encode(
            [query],
            normalize_embeddings=True,
            show_progress_bar=False,
        )[0]
        semantic = (self._embeddings @ query_vec).astype(float)
        keyword_boost = np.array(
            [float(_score(query, entry)) for entry in KNOWLEDGE],
            dtype=float,
        )
        graph_scores = retrieval_scores(query)
        graph_boost = np.array([graph_scores.get(entry["id"], 0.0) for entry in KNOWLEDGE], dtype=float)
        return semantic + keyword_boost * 0.025 + graph_boost * 0.08

    def _raw_scores(self, query: str):
        import numpy as np

        query_vec = self._model.encode(
            [query],
            normalize_embeddings=True,
            show_progress_bar=False,
        )[0]
        semantic = (self._embeddings @ query_vec).astype(float)
        keyword_boost = np.array(
            [float(_score(query, entry)) for entry in KNOWLEDGE],
            dtype=float,
        )
        graph_scores = retrieval_scores(query)
        graph_boost = np.array([graph_scores.get(entry["id"], 0.0) for entry in KNOWLEDGE], dtype=float)
        return semantic, keyword_boost, graph_boost

    def retrieve(self, query: str) -> dict | None:
        if not query.strip():
            return None
        semantic, keyword_boost, graph_boost = self._raw_scores(query)
        if float(keyword_boost.max()) == 0 and float(semantic.max()) < 0.62:
            return None
        scores = semantic + keyword_boost * 0.025 + graph_boost * 0.08
        best_index = int(scores.argmax())
        if scores[best_index] < 0.32:
            return None
        return KNOWLEDGE[best_index]

    def rank(self, query: str, limit: int = 5) -> list[dict]:
        """返回融合排序：语义余弦分 + 规范化关键词命中加权。"""
        if not query.strip():
            return []
        semantic, keyword_boost, graph_boost = self._raw_scores(query)
        fused = semantic + keyword_boost * 0.025 + graph_boost * 0.08
        order = fused.argsort()[::-1][:limit]
        allowed = not (float(keyword_boost.max()) == 0 and float(semantic.max()) < 0.62)
        return [
            {
                "entry": KNOWLEDGE[int(index)],
                "score": float(fused[index]),
                "semantic_score": float(semantic[index]),
                "keyword_score": float(keyword_boost[index]),
                "graph_score": float(graph_boost[index]),
                "matched": allowed and float(fused[index]) >= 0.32,
            }
            for index in order
        ]

    def search(self, query: str = "", category: str = "") -> list[dict]:
        if query.strip():
            scores = self._scores(query)
            ranked = [
                (entry, float(score))
                for entry, score in zip(KNOWLEDGE, scores)
                if score >= 0.2
            ]
            ranked.sort(key=lambda item: item[1], reverse=True)
        else:
            ranked = [(entry, 0.0) for entry in KNOWLEDGE]

        return [
            entry
            for entry, _ in ranked
            if not category or category == "全部" or entry["category"] == category
        ]


@lru_cache(maxsize=1)
def _build_retriever(mode: str):
    if mode == "semantic":
        return SemanticRetriever()
    if mode == "qdrant":
        return QdrantRetriever()
    if mode == "tfidf":
        return TfidfRetriever()
    return KeywordRetriever()


def configured_mode() -> str:
    mode = (os.getenv("MARINE_RETRIEVER") or settings_store.get("retriever", "semantic")).lower()
    if mode not in {"keyword", "tfidf", "semantic", "qdrant"}:
        mode = "semantic"
    return mode


def get_retriever():
    try:
        return _build_retriever(configured_mode())
    except Exception:
        return _build_retriever("tfidf")


def rebuild_index() -> None:
    _build_retriever.cache_clear()
    get_retriever()
