"""RAG retriever — bridges LLM embeddings with pgvector."""

from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.repositories.recipe import RecipeRepository
from app.llm.embeddings import get_embedding_model
from app.models.schemas import MealRequest, RecipeCandidate
from app.rag.query_builder import QueryBuilder

logger = logging.getLogger(__name__)


class RAGRetriever:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._recipe_repo = RecipeRepository(session)
        self._embeddings = get_embedding_model()

    async def retrieve(self, request: MealRequest) -> list[RecipeCandidate]:
        """Retrieve recipe candidates based on the request type."""
        if request.recipe_name:
            return await self._exact_search(request)

        if request.wants_new_recipe:
            return []  # Handled by web search tool

        if QueryBuilder.needs_embedding(request):
            return await self._semantic_search(request)

        return await self._random_search(request)

    async def _exact_search(self, request: MealRequest) -> list[RecipeCandidate]:
        """SQL-based name lookup."""
        assert request.recipe_name is not None
        recipes = await self._recipe_repo.get_by_name(request.recipe_name)
        if not recipes:
            recipes = await self._recipe_repo.search_by_name_fuzzy(request.recipe_name)
        return [self._to_candidate(r, score=1.0) for r in recipes]

    async def _semantic_search(self, request: MealRequest) -> list[RecipeCandidate]:
        """pgvector similarity search."""
        query_text = QueryBuilder.build_query_text(request)
        query_embedding = await self._embeddings.aembed_query(query_text)

        recipes = await self._recipe_repo.semantic_search(
            query_embedding=query_embedding,
            meal_type=request.meal_type,
        )
        return [self._to_candidate(r, score=1.0) for r in recipes]

    async def _random_search(self, request: MealRequest) -> list[RecipeCandidate]:
        """Random recipe selection."""
        recipes = await self._recipe_repo.get_random(
            meal_type=request.meal_type,
        )
        return [self._to_candidate(r, score=0.0) for r in recipes]

    @staticmethod
    def _to_candidate(recipe, score: float = 0.0) -> RecipeCandidate:
        return RecipeCandidate(
            recipe_id=recipe.id,
            name=recipe.name,
            description=recipe.description,
            ingredients=recipe.ingredients if isinstance(recipe.ingredients, list) else list(recipe.ingredients),
            meal_types=recipe.meal_types if isinstance(recipe.meal_types, list) else list(recipe.meal_types),
            criteria=recipe.criteria if isinstance(recipe.criteria, list) else list(recipe.criteria),
            cuisine=recipe.cuisine,
            instructions=recipe.instructions if isinstance(recipe.instructions, list) else list(recipe.instructions),
            similarity_score=score,
        )
