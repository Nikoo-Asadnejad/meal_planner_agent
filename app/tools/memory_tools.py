"""Memory tools — for reading/writing user preferences."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.preference import PreferenceRepository
from app.db.repositories.meal_history import MealHistoryRepository


class MemoryToolSet:
    """Instantiated memory tools with database session."""

    def __init__(self, session: AsyncSession) -> None:
        self._pref_repo = PreferenceRepository(session)
        self._history_repo = MealHistoryRepository(session)

    async def get_user_context(self, user_id: uuid.UUID) -> dict:
        """Load full user context for CAG."""
        ctx = await self._pref_repo.get_user_context(user_id)
        recent = await self._history_repo.get_recent_recipe_names(user_id)
        return ctx.model_dump() | {"recent_meals": recent}

    async def save_memory(
        self, user_id: uuid.UUID, pref_type: str, value: str, confidence: float = 1.0
    ) -> dict:
        """Save a user preference."""
        pref = await self._pref_repo.save_memory(
            user_id=user_id,
            pref_type=pref_type,
            value=value,
            confidence=confidence,
        )
        return {"saved": True, "id": str(pref.id)}

    async def get_recent_meals(self, user_id: uuid.UUID) -> list[str]:
        """Get recently planned meals."""
        return await self._history_repo.get_recent_recipe_names(user_id)
