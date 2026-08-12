"""Graph node: memory extraction (runs in parallel with routing)."""

from __future__ import annotations

import logging

from app.agents.memory_extractor_agent import MemoryExtractorAgent
from app.models.schemas import MemoryUpdate

logger = logging.getLogger(__name__)


async def extract_memory_updates(
    state: dict,
    extractor: MemoryExtractorAgent,
) -> dict:
    """Extract long-term memory from the conversation.

    Runs in parallel with route_request.
    """
    messages = state.get("messages", [])
    if not messages:
        return {"memory_updates": []}

    from langchain_core.messages import HumanMessage
    last_msg = ""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            last_msg = msg.content
            break

    updates = await extractor.extract(last_msg)
    if updates:
        logger.info("Extracted %d memory updates", len(updates))
        for u in updates:
            logger.info("  %s: %s (confidence=%.2f)", u.type, u.value, u.confidence)

    return {"memory_updates": updates}
