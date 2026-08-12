"""Short-term memory — current conversation context via LangGraph state.

The conversation messages list IS the short-term memory.
LangGraph's checkpointer handles persistence of graph execution state.
"""

from __future__ import annotations

import uuid

from langchain_core.messages import AIMessage, HumanMessage

from app.db.repositories.conversation import ConversationRepository


class ShortTermMemory:
    """Manages short-term conversation persistence."""

    def __init__(self, session) -> None:
        self._conversation_repo = ConversationRepository(session)

    async def load_history(
        self, conversation_id: uuid.UUID, limit: int = 20
    ) -> list[HumanMessage | AIMessage]:
        """Load recent conversation messages as LangChain messages."""
        rows = await self._conversation_repo.get_history(conversation_id, limit)
        messages = []
        for row in rows:
            if row.role == "user":
                messages.append(HumanMessage(content=row.content))
            elif row.role == "assistant":
                messages.append(AIMessage(content=row.content))
        return messages

    async def persist_message(
        self,
        conversation_id: uuid.UUID,
        user_id: uuid.UUID,
        role: str,
        content: str,
    ) -> None:
        """Save a conversation message to PostgreSQL."""
        await self._conversation_repo.save_message(
            conversation_id, user_id, role, content
        )
