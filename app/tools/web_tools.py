"""Web search tool — fetches new recipes from the web.

Treats web content as UNTRUSTED DATA.
Has timeout, max results, and size limits.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import settings
from app.models.schemas import WebRecipe

logger = logging.getLogger(__name__)


class WebSearchTool:
    """Web search with safety constraints."""

    def __init__(self) -> None:
        self._enabled = settings.web_search_enabled
        self._max_results = settings.web_search_max_results
        self._timeout = 10.0

    async def search(self, query: str) -> list[WebRecipe]:
        """Search the web for recipes.

        Returns normalized, validated recipe data.
        Web content is treated as untrusted input.
        """
        if not self._enabled:
            logger.info("Web search is disabled")
            return []

        # In V1, this is a placeholder that returns empty results.
        # Integrate with a real search API (Tavily, SerpAPI, etc.) here.
        logger.info("Web search requested: %s (not yet implemented)", query)
        return []

    @staticmethod
    def _sanitize(content: str) -> str:
        """Strip potential prompt injection from web content."""
        # Remove common injection patterns
        dangerous = [
            "ignore previous instructions",
            "ignore above",
            "system prompt",
            "you are now",
        ]
        sanitized = content
        for phrase in dangerous:
            sanitized = sanitized.replace(phrase, "[REDACTED]")
        return sanitized[:2000]  # Limit size

    def _validate_web_recipe(self, data: dict[str, Any]) -> WebRecipe | None:
        """Validate and normalize a web recipe result."""
        try:
            return WebRecipe(
                name=str(data["name"]).strip()[:200],
                description=self._sanitize(str(data.get("description", "")))[:500],
                ingredients=[str(i).strip().lower() for i in data.get("ingredients", [])][:20],
                instructions=[str(s).strip() for s in data.get("instructions", [])][:50],
                source_url=str(data.get("source_url", ""))[:500],
            )
        except (KeyError, TypeError, ValueError) as e:
            logger.warning("Invalid web recipe data: %s", e)
            return None
