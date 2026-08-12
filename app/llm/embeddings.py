"""Embedding model abstraction."""

from __future__ import annotations

from langchain_core.embeddings import Embeddings

from app.config import settings


def get_embedding_model() -> Embeddings:
    """Return the configured embedding model."""
    from langchain_ollama import OllamaEmbeddings

    return OllamaEmbeddings(
        base_url=settings.ollama_base_url,
        model=settings.embedding_model,
    )
