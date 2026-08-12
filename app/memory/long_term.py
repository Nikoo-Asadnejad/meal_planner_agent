"""Long-term memory — persistent user preferences and meal history.

This data is loaded deterministically (CAG) into every meal-planning request.
"""

from __future__ import annotations

import uuid
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.preference import PreferenceRepository
from app.db.repositories.meal_history import MealHistoryRepository
from app.models.schemas import UserContext

logger = logging.getLogger(__name__)


class LongTermMemory:
    """Manages persistent user preferences and meal history."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._pref_repo = PreferenceRepository(session)
        self._history_repo = MealHistoryRepository(session)

    async def load_user_context(self, user_id: uuid.UUID) -> UserContext:
        """CAG: Load all user context deterministically."""
        context = await self._pref_repo.get_user_context(user_id)
        recent_names = await self._history_repo.get_recent_recipe_names(user_id)
        context.recent_meals = recent_names
        return context

    async def save_preference(
        self,
        user_id: uuid.UUID,
        pref_type: str,
        value: str,
        confidence: float = 1.0,
        source: str = "conversation",
    ) -> None:
        """Persist a learned preference."""
        await self._pref_repo.save_memory(
            user_id=user_id,
            pref_type=pref_type,
            value=value,
            confidence=confidence,
            source=source,
        )
        logger.info(
            "Saved preference: user=%s type=%s value=%s",
            user_id, pref_type, value,
        )

    async def save_meal(
        self,
        user_id: uuid.UUID,
        recipe_name: str,
        meal_type: str | None = None,
        recipe_id: uuid.UUID | None = None,
        source: str = "database",
    ) -> None:
        """Persist a meal to history."""
        await self._history_repo.save(
            user_id=user_id,
            recipe_name=recipe_name,
            meal_type=meal_type,
            recipe_id=recipe_id,
            source=source,
        )
        logger.info(
            "Saved meal history: user=%s recipe=%s",
            user_id, recipe_name,
        )

    async def get_recent_recipe_ids(
        self, user_id: uuid.UUID
    ) -> list[uuid.UUID]:
        """Get recent recipe IDs for anti-repetition filtering."""
        return await self._history_repo.get_recent_recipe_ids(user_id)
