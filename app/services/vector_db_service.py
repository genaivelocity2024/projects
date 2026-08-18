"""
Implements the "VECTORDB (product_details, Policy_details)" box from Dia.2,
feeding the "RAG BASED TOOL" <-> "Policy, Product Details, PDF" loop in Dia.1.

Default backend: Chroma (local, disk-persisted). Swap `_get_collection` for
Azure AI Search / Pinecone / pgvector in production without touching callers.
"""
from __future__ import annotations

import chromadb

from app.core.config import get_settings

settings = get_settings()

_client = None
_collection = None


def _get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=settings.vector_db_path)
        _collection = _client.get_or_create_collection(name=settings.vector_collection)
    return _collection


def ingest_document(doc_id: str, text: str, metadata: dict) -> None:
    """metadata example: {"doc_type": "policy" | "product", "prod_id": "P-100"}"""
    collection = _get_collection()
    collection.upsert(ids=[doc_id], documents=[text], metadatas=[metadata])


def retrieve(query: str, top_k: int = 4, doc_type: str | None = None, prod_id: str | None = None) -> list[dict]:
    collection = _get_collection()
    where = {}
    if doc_type:
        where["doc_type"] = doc_type
    if prod_id:
        where["prod_id"] = prod_id

    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        where=where or None,
    )
    hits = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    for doc, meta in zip(docs, metas):
        hits.append({"text": doc, "metadata": meta})
    return hits
