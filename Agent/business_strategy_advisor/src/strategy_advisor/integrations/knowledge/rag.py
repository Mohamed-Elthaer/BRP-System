"""Document ingestion and retrieval using Docling, fastembed and Qdrant."""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import List, Optional

from ...core.logging import get_logger

logger = get_logger("knowledge.rag")

COLLECTION = "brp_business_knowledge"
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DIM = 384


class KnowledgeStore:
    def __init__(self, data_dir: str | None = None) -> None:
        self.data_dir = Path(data_dir or os.getenv("KNOWLEDGE_DATA_DIR", "./data/knowledge"))
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.docs_dir = self.data_dir / "documents"
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.data_dir / "documents.json"
        self._client = None
        self._embedder = None

    def _client_instance(self):
        if self._client is None:
            from qdrant_client import QdrantClient, models
            self._client = QdrantClient(path=str(self.data_dir / "qdrant"))
            names = [c.name for c in self._client.get_collections().collections]
            if COLLECTION not in names:
                self._client.create_collection(collection_name=COLLECTION,
                    vectors_config=models.VectorParams(size=EMBEDDING_DIM, distance=models.Distance.COSINE))
        return self._client

    def _embedder_instance(self):
        if self._embedder is None:
            from fastembed import TextEmbedding
            model = os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
            self._embedder = TextEmbedding(model_name=model)
        return self._embedder

    def _load_index(self) -> dict:
        if self.index_file.exists():
            try:
                return json.loads(self.index_file.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                return {}
        return {}

    def _save_index(self, idx: dict) -> None:
        self.index_file.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")

    def ingest(self, file_path: str, document_name: str, business_scope: str, document_type: str = "") -> dict:
        path = Path(file_path)
        if not path.exists():
            return {"status": "error", "error": "file not found"}
        suffix = path.suffix.lower()
        if suffix not in (".pdf", ".docx", ".xlsx", ".pptx", ".txt", ".md", ".csv"):
            return {"status": "error", "error": f"unsupported file type: {suffix}"}
        try:
            from docling.document_converter import DocumentConverter
            converter = DocumentConverter()
            conv = converter.convert(str(path))
            text = conv.document.export_to_markdown()
        except Exception as exc:  # noqa: BLE001
            # fallback for plain text
            if suffix in (".txt", ".md", ".csv"):
                text = path.read_text(encoding="utf-8", errors="replace")
            else:
                return {"status": "error", "error": f"Docling extraction failed: {exc}"}
        content_hash = hashlib.sha256(text.encode()).hexdigest()
        document_id = hashlib.sha1(f"{business_scope}:{document_name}".encode()).hexdigest()[:16]
        idx = self._load_index()
        if idx.get(document_id, {}).get("content_hash") == content_hash:
            return {"status": "already_indexed", "document_id": document_id}
        # simple chunking by paragraphs / pages
        chunks = []
        parts = [p.strip() for p in text.split("\n\n") if p.strip()]
        for i, part in enumerate(parts):
            if len(part) > 1200:
                for j in range(0, len(part), 1000):
                    chunks.append({"text": part[j:j+1000], "chunk_id": f"{document_id}-{i}-{j}"})
            else:
                chunks.append({"text": part, "chunk_id": f"{document_id}-{i}"})
        vectors = list(self._embedder_instance().embed([c["text"] for c in chunks]))
        points = []
        for k, (chunk, vec) in enumerate(zip(chunks, vectors)):
            points.append({
                "id": k + int(time.time() * 1000) % 1000000,
                "vector": list(vec),
                "payload": {"document_id": document_id, "business_scope": business_scope,
                            "document_name": document_name, "document_type": document_type,
                            "chunk_id": chunk["chunk_id"], "content": chunk["text"],
                            "page_number": None, "section": None,
                            "upload_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
            })
        from qdrant_client import models
        client = self._client_instance()
        # remove old points for this document
        client.delete(collection_name=COLLECTION,
                      points_selector=models.Filter(must=[models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id))]))
        pstructs = [models.PointStruct(id=p["id"], vector=p["vector"], payload=p["payload"]) for p in points]
        client.upsert(collection_name=COLLECTION, points=pstructs)
        idx[document_id] = {"document_name": document_name, "business_scope": business_scope,
                            "content_hash": content_hash, "chunks": len(chunks), "document_type": document_type}
        self._save_index(idx)
        return {"status": "ok", "document_id": document_id, "chunks": len(chunks)}

    def search(self, query: str, business_scope: str, limit: int = 5, document_type: Optional[str] = None) -> dict:
        try:
            vec = list(self._embedder_instance().embed([query]))[0]
        except Exception as exc:  # noqa: BLE001
            return {"status": "error", "error": f"embedding failed: {exc}", "results": []}
        from qdrant_client import models
        conditions = [models.FieldCondition(key="business_scope", match=models.MatchValue(value=business_scope))]
        if document_type:
            conditions.append(models.FieldCondition(key="document_type", match=models.MatchValue(value=document_type)))
        try:
            hits = self._client_instance().query_points(collection_name=COLLECTION, query=list(vec),
                                                        limit=min(limit, 20), query_filter=models.Filter(must=conditions))
        except Exception as exc:  # noqa: BLE001
            return {"status": "error", "error": f"qdrant query failed: {exc}", "results": []}
        results = []
        for h in hits.points:
            p = h.payload or {}
            results.append({"evidence_id": f"doc:{p.get('document_id')}:{p.get('chunk_id')}",
                            "document_id": p.get("document_id"), "document_name": p.get("document_name"),
                            "chunk_id": p.get("chunk_id"), "content": p.get("content"),
                            "page_number": p.get("page_number"), "section": p.get("section"),
                            "score": h.score, "source": "brp_knowledge"})
        return {"status": "ok", "results": results}

    def get_document(self, document_id: str, business_scope: str) -> dict:
        idx = self._load_index()
        doc = idx.get(document_id)
        if not doc or doc.get("business_scope") != business_scope:
            return {"status": "not_found", "document_id": document_id}
        try:
            from qdrant_client import models
            client = self._client_instance()
            scroll = client.scroll(collection_name=COLLECTION,
                                   scroll_filter=models.Filter(must=[
                                       models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id)),
                                       models.FieldCondition(key="business_scope", match=models.MatchValue(value=business_scope))]),
                                   limit=100)[0]
            chunks = [p.payload.get("content") for p in scroll]
            return {"status": "ok", "document_id": document_id, "document_name": doc.get("document_name"),
                    "chunks": chunks}
        except Exception as exc:  # noqa: BLE001
            return {"status": "error", "error": str(exc)}

    def list_sources(self, business_scope: str) -> dict:
        idx = self._load_index()
        return {"status": "ok", "sources": [{"document_id": k, **v} for k, v in idx.items()
                                             if v.get("business_scope") == business_scope]}
