"""Meal history repository — anti-repetition data source."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import select, func

from app.config import settings
from app.db.models import MealHistory

if TYPE_CHECKING:
    from typing import Sequence


class MealHistoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_recent_recipe_ids(
        self, user_id: uuid.UUID
    ) -> list[uuid.UUID]:
        """Get recipe IDs planned within the history window."""
        window = timedelta(days=settings.meal_history_window_days)
        cutoff = datetime.now(timezone.utc) - window

        stmt = (
            select(MealHistory.recipe_id)
            .where(
                MealHistory.user_id == user_id,
                MealHistory.planned_at >= cutoff,
                MealHistory.recipe_id.isnot(None),
            )
        )
        result = await self._session.execute(stmt)
        return [row for row in result.scalars().all()]

    async def get_recent_recipe_names(
        self, user_id: uuid.UUID
    ) -> list[str]:
        """Get recipe names planned within the history window."""
        window = timedelta(days=settings.meal_history_window_days)
        cutoff = datetime.now(timezone.utc) - window

        stmt = (
            select(MealHistory.recipe_name)
            .where(
                MealHistory.user_id == user_id,
                MealHistory.planned_at >= cutoff,
            )
            .order_by(MealHistory.planned_at.desc())
            .limit(20)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def save(
        self,
        user_id: uuid.UUID,
        recipe_name: str,
        meal_type: str | None = None,
        recipe_id: uuid.UUID | None = None,
        source: str = "database",
    ) -> MealHistory:
        entry = MealHistory(
            user_id=user_id,
            recipe_id=recipe_id,
            recipe_name=recipe_name,
            meal_type=meal_type,
            source=source,
        )
        self._session.add(entry)
        await self._session.flush()
        return entry

    async def is_recently_planned(
        self, user_id: uuid.UUID, recipe_name: str
    ) -> bool:
        window = timedelta(days=settings.meal_history_window_days)
        cutoff = datetime.now(timezone.utc) - window

        stmt = (
            select(func.count())
            .select_from(MealHistory)
            .where(
                MealHistory.user_id == user_id,
                MealHistory.recipe_name.ilike(recipe_name),
                MealHistory.planned_at >= cutoff,
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar() > 0
