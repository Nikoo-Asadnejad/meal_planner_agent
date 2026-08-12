"""Graph nodes: context loading (CAG + short-term memory)."""

from __future__ import annotations

import uuid
import logging

from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.conversation import ConversationRepository
from app.db.repositories.preference import PreferenceRepository
from app.db.repositories.meal_history import MealHistoryRepository
from app.memory.cag import build_cag_context
from app.models.schemas import UserContext

logger = logging.getLogger(__name__)


def load_short_term_memory(state: dict, session: AsyncSession) -> dict:
    """Load recent conversation messages into the state.

    In production, this loads from PostgreSQL.
    LangGraph's checkpointer handles graph state persistence.
    """
    conversation_id = uuid.UUID(state["conversation_id"])
    repo = ConversationRepository(session)

    # Messages are already in state via add_messages reducer
    # This node ensures DB persistence of the latest user message
    messages = state.get("messages", [])
    user_id = uuid.UUID(state["user_id"])

    if messages and isinstance(messages[-1], HumanMessage):
        import asyncio
        # We're inside a sync-ish graph node but the repo is async.
        # The graph runner wraps nodes in async context.
        # For now, return state unchanged — persistence happens in persist node.
        pass

    return {}


async def load_user_context_node(state: dict, session: AsyncSession) -> dict:
    """CAG: Load user context deterministically from PostgreSQL.

    This is NOT semantic retrieval.
    This runs in parallel with memory extraction.
    """
    user_id = uuid.UUID(state["user_id"])
    pref_repo = PreferenceRepository(session)
    history_repo = MealHistoryRepository(session)

    context = await pref_repo.get_user_context(user_id)
    recent_names = await history_repo.get_recent_recipe_names(user_id)
    context.recent_meals = recent_names

    logger.info(
        "Loaded CAG context for user %s: %d allergies, %d dislikes, %d likes, %d recent meals",
        user_id,
        len(context.allergies),
        len(context.dislikes),
        len(context.likes),
        len(context.recent_meals),
    )

    return {"user_context": context}


def build_context_string(context: UserContext) -> str:
    """Build the CAG context string for prompt injection."""
    return build_cag_context(context)
