"""Recipe repository — SQL, vector search, and random retrieval."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import Text, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import select, func

from app.config import settings
from app.db.models import Recipe
from app.models.schemas import RecipeCandidate

if TYPE_CHECKING:
    from typing import Sequence


class RecipeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_name(self, name: str) -> Sequence[Recipe]:
        """Exact / fuzzy name search using SQL."""
        stmt = select(Recipe).where(func.lower(Recipe.name) == name.lower())
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def search_by_name_fuzzy(self, name: str, limit: int = 5) -> Sequence[Recipe]:
        """Trigram fuzzy search on recipe name."""
        stmt = (
            select(Recipe)
            .where(Recipe.name.ilike(f"%{name}%"))
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def semantic_search(
        self,
        query_embedding: list[float],
        meal_type: str | None = None,
        top_k: int | None = None,
        exclude_recipe_ids: list[uuid.UUID] | None = None,
    ) -> Sequence[Recipe]:
        """Vector similarity search via pgvector."""
        k = top_k or settings.rag_top_k
        dim = settings.embedding_dimension

        stmt = (
            select(Recipe)
            .order_by(Recipe.embedding.cosine_distance(query_embedding))
            .limit(k)
        )

        if meal_type:
            stmt = stmt.where(text(f"'{meal_type}' = ANY(\"recipes\".meal_types)"))

        if exclude_recipe_ids:
            stmt = stmt.where(Recipe.id.notin_(exclude_recipe_ids))

        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def get_random(
        self,
        meal_type: str | None = None,
        exclude_recipe_ids: list[uuid.UUID] | None = None,
        limit: int = 5,
    ) -> Sequence[Recipe]:
        """Random recipe selection filtered by meal type and exclusions."""
        stmt = select(Recipe).order_by(func.random()).limit(limit)

        if meal_type:
            stmt = stmt.where(text(f"'{meal_type}' = ANY(\"recipes\".meal_types)"))

        if exclude_recipe_ids:
            stmt = stmt.where(Recipe.id.notin_(exclude_recipe_ids))

        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def get_by_id(self, recipe_id: uuid.UUID) -> Recipe | None:
        stmt = select(Recipe).where(Recipe.id == recipe_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def save(self, recipe: Recipe) -> Recipe:
        self._session.add(recipe)
        await self._session.flush()
        return recipe

    async def get_all(self, limit: int = 100) -> Sequence[Recipe]:
        stmt = select(Recipe).limit(limit)
        result = await self._session.execute(stmt)
        return result.scalars().all()
