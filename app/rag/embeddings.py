"""Embedding utilities for RAG pipeline."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.embeddings import Embeddings

from app.config import settings


def get_embedding_model() -> Embeddings:
    """Return the configured embedding model via Ollama."""
    from langchain_ollama import OllamaEmbeddings

    return OllamaEmbeddings(
        base_url=settings.ollama_base_url,
        model=settings.embedding_model,
    )


def create_searchable_text(recipe: dict[str, Any]) -> str:
    """Build the text that gets embedded.

    Embed the ingredients + criteria + meal types, NOT the full recipe instructions.
    """
    parts = []

    parts.append(f"Recipe: {recipe.get('name', '')}")

    ingredients = recipe.get("ingredients", [])
    if ingredients:
        parts.append(f"Ingredients: {', '.join(str(i) for i in ingredients)}")

    meal_types = recipe.get("meal_types", [])
    if meal_types:
        parts.append(f"Meal types: {', '.join(meal_types)}")

    cuisine = recipe.get("cuisine")
    if cuisine:
        parts.append(f"Cuisine: {cuisine}")

    criteria = recipe.get("criteria", [])
    if criteria:
        parts.append(f"Criteria: {', '.join(criteria)}")

    description = recipe.get("description")
    if description:
        parts.append(f"Description: {description}")

    return "\n".join(parts)


def create_query_embedding_text(request: dict[str, Any]) -> str:
    """Build the text for embedding a user query."""
    parts = []

    if request.get("ingredients"):
        parts.append(f"Ingredients: {', '.join(request['ingredients'])}")

    if request.get("criteria"):
        parts.append(f"Criteria: {', '.join(request['criteria'])}")

    if request.get("meal_type"):
        parts.append(f"Meal type: {request['meal_type']}")

    if request.get("description"):
        parts.append(request["description"])

    return "\n".join(parts)
