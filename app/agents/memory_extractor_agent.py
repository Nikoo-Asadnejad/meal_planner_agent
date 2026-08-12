"""Memory extractor agent — wraps the memory extraction logic."""

from __future__ import annotations

import logging

from app.llm.provider import LLMProvider
from app.memory.extractor import MemoryExtractor
from app.models.schemas import MemoryUpdate

logger = logging.getLogger(__name__)


class MemoryExtractorAgent:
    """Extracts long-term memory from conversation messages."""

    def __init__(self, llm: LLMProvider) -> None:
        self._extractor = MemoryExtractor(llm)

    async def extract(self, message: str) -> list[MemoryUpdate]:
        """Extract memory updates from a user message."""
        return await self._extractor.extract(message)
