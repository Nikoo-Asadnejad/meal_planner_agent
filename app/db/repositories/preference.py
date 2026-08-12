"""User preference repository — CAG data source."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import select

from app.db.models import UserPreference
from app.models.schemas import UserContext

if TYPE_CHECKING:
    from typing import Sequence


class PreferenceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_user_context(self, user_id: uuid.UUID) -> UserContext:
        """Load all user preferences for CAG context construction."""
        stmt = select(UserPreference).where(UserPreference.user_id == user_id)
        result = await self._session.execute(stmt)
        prefs = result.scalars().all()

        context = UserContext()
        for p in prefs:
            match p.preference_type.lower():
                case "allergy":
                    context.allergies.append(p.value)
                case "dislike":
                    context.dislikes.append(p.value)
                case "like":
                    context.likes.append(p.value)
        return context

    async def save_memory(
        self,
        user_id: uuid.UUID,
        pref_type: str,
        value: str,
        confidence: float = 1.0,
        source: str = "conversation",
    ) -> UserPreference:
        """Upsert a user preference."""
        stmt = select(UserPreference).where(
            UserPreference.user_id == user_id,
            UserPreference.preference_type == pref_type,
            UserPreference.value == value,
        )
        result = await self._session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            existing.confidence = confidence
            existing.source = source
            return existing

        pref = UserPreference(
            user_id=user_id,
            preference_type=pref_type,
            value=value,
            confidence=confidence,
            source=source,
        )
        self._session.add(pref)
        await self._session.flush()
        return pref

    async def get_allergies(self, user_id: uuid.UUID) -> list[str]:
        stmt = (
            select(UserPreference.value)
            .where(
                UserPreference.user_id == user_id,
                UserPreference.preference_type == "allergy",
            )
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_dislikes(self, user_id: uuid.UUID) -> list[str]:
        stmt = (
            select(UserPreference.value)
            .where(
                UserPreference.user_id == user_id,
                UserPreference.preference_type == "dislike",
            )
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
