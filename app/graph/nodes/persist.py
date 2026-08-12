"""Graph node: persist memory updates and meal history.

Runs after validation.
Deterministic code — no LLM involved.
"""

from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.conversation import ConversationRepository
from app.db.repositories.meal_history import MealHistoryRepository
from app.db.repositories.preference import PreferenceRepository
from app.models.schemas import MealCandidate, MemoryUpdate

logger = logging.getLogger(__name__)


async def persist_memory_and_meal(state: dict, session: AsyncSession) -> dict:
    """Persist memory updates and meal history to PostgreSQL.

    This is deterministic code — no LLM.
    """
    user_id = uuid.UUID(state["user_id"])
    conversation_id = uuid.UUID(state["conversation_id"])
    memory_updates: list[MemoryUpdate] = state.get("memory_updates", [])
    selected_meal: MealCandidate | None = state.get("selected_meal")
    messages = state.get("messages", [])

    pref_repo = PreferenceRepository(session)
    history_repo = MealHistoryRepository(session)
    convo_repo = ConversationRepository(session)

    # Persist the user message
    for msg in messages:
        from langchain_core.messages import HumanMessage, AIMessage
        if isinstance(msg, HumanMessage):
            await convo_repo.save_message(conversation_id, user_id, "user", msg.content)
        elif isinstance(msg, AIMessage):
            await convo_repo.save_message(conversation_id, user_id, "assistant", msg.content)

    # Persist memory updates (likes, dislikes, allergies)
    for update in memory_updates:
        await pref_repo.save_memory(
            user_id=user_id,
            pref_type=update.type,
            value=update.value,
            confidence=update.confidence,
            source="conversation",
        )
        logger.info("Persisted memory: %s = %s", update.type, update.value)

    # Persist meal history
    if selected_meal:
        await history_repo.save(
            user_id=user_id,
            recipe_name=selected_meal.name,
            meal_type=selected_meal.meal_type,
            recipe_id=selected_meal.recipe_id,
            source=selected_meal.source,
        )
        logger.info("Persisted meal: %s", selected_meal.name)

    return {}
