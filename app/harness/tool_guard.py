"""Tool guard — validates tool arguments and permissions before execution.

LLM decides WHAT is needed.
Application decides WHETHER it is allowed.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Coroutine

from app.models.schemas import NodeResult

logger = logging.getLogger(__name__)


class ToolGuard:
    """Validates tool calls before execution."""

    ALLOWED_TOOLS: set[str] = {
        "search_recipe_by_name",
        "search_recipes_semantically",
        "get_random_recipe",
        "search_web_for_recipe",
        "get_user_context",
        "get_recent_meals",
        "save_memory",
        "save_meal_history",
    }

    def validate_tool_call(self, tool_name: str, arguments: dict[str, Any]) -> NodeResult:
        """Validate a tool call before execution."""
        if tool_name not in self.ALLOWED_TOOLS:
            return NodeResult(
                success=False,
                error=f"Tool not allowed: {tool_name}",
            )

        # Validate arguments are present and non-empty where required
        if not arguments:
            return NodeResult(
                success=False,
                error="Tool arguments cannot be empty",
            )

        return NodeResult(success=True, data={"tool": tool_name, "arguments": arguments})

    async def execute_with_guard(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        handler: Callable[..., Coroutine[Any, Any, Any]],
    ) -> NodeResult:
        """Validate and execute a tool call."""
        validation = self.validate_tool_call(tool_name, arguments)
        if not validation.success:
            return validation

        try:
            result = await handler(**arguments)
            return NodeResult(success=True, data=result)
        except Exception as e:
            logger.error("Tool execution failed: %s - %s", tool_name, e)
            return NodeResult(success=False, error=f"Tool error: {e}")
