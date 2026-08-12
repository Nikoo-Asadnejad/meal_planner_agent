"""Memory extraction — LLM-based extraction of long-term preferences.

Conservative: only stores explicit long-term preferences.
"""

from __future__ import annotations

import json
import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm.provider import LLMProvider
from app.llm.prompts import EXTRACT_MEMORY
from app.models.schemas import MemoryUpdate

logger = logging.getLogger(__name__)


class MemoryExtractor:
    """Extracts long-term memory updates from conversation messages."""

    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def extract(self, message: str) -> list[MemoryUpdate]:
        """Extract memory updates from a user message."""
        prompt = EXTRACT_MEMORY.format(message=message)

        response = await self._llm.chat_model.ainvoke(
            [
                SystemMessage(content="You are a memory extractor. Respond with JSON only."),
                HumanMessage(content=prompt),
            ]
        )

        try:
            return self._parse_response(response.content)
        except Exception as e:
            logger.warning("Failed to parse memory extraction: %s", e)
            return []

    def _parse_response(self, content: str) -> list[MemoryUpdate]:
        """Parse the LLM response into MemoryUpdate objects."""
        # Extract JSON from possible markdown code blocks
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
        text = json_match.group(1).strip() if json_match else content.strip()
        text = re.sub(r"^[^{]*", "", text)
        text = re.sub(r"[^}]*$", "", text)

        data = json.loads(text)
        updates = []
        for item in data.get("updates", []):
            updates.append(MemoryUpdate(
                type=item["type"],
                value=item["value"].strip().lower(),
                confidence=float(item.get("confidence", 0.8)),
                reason=item.get("reason", ""),
            ))
        return updates
