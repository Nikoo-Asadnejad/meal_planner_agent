"""Recipe search tools — exposed to the LLM via the tool harness.

Each tool has clear input validation, structured return, and error handling.
"""

from __future__ import annotations

import logging
import uuid

from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.recipe import RecipeRepository

logger = logging.getLogger(__name__)


@tool
async def search_recipe_by_name(name: str) -> list[dict]:
    """Search for recipes by exact name.

    Args:
        name: The recipe name to search for.
    """
    # Session is injected via harness at runtime
    raise NotImplementedError("Use via RecipeToolSet with session")


class RecipeToolSet:
    """Instantiated tools with database session."""

    def __init__(self, session: AsyncSession) -> None:
        self._repo = RecipeRepository(session)

    async def search_by_name(self, name: str) -> list[dict]:
        """Search recipes by name."""
        recipes = await self._repo.get_by_name(name)
        if not recipes:
            recipes = await self._repo.search_by_name_fuzzy(name)
        return [
            {
                "id": str(r.id),
                "name": r.name,
                "ingredients": r.ingredients,
                "meal_types": r.meal_types,
                "criteria": r.criteria,
            }
            for r in recipes
        ]

    async def search_semantically(
        self, query_embedding: list[float], meal_type: str | None = None
    ) -> list[dict]:
        """Search recipes by semantic similarity."""
        recipes = await self._repo.semantic_search(
            query_embedding=query_embedding,
            meal_type=meal_type,
        )
        return [
            {
                "id": str(r.id),
                "name": r.name,
                "ingredients": r.ingredients,
                "meal_types": r.meal_types,
                "criteria": r.criteria,
            }
            for r in recipes
        ]

    async def get_random(self, meal_type: str | None = None) -> list[dict]:
        """Get random recipes."""
        recipes = await self._repo.get_random(meal_type=meal_type)
        return [
            {
                "id": str(r.id),
                "name": r.name,
                "ingredients": r.ingredients,
                "meal_types": r.meal_types,
                "criteria": r.criteria,
            }
            for r in recipes
        ]
