"""Response generator — produces the final natural language response."""

from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm.provider import LLMProvider
from app.llm.prompts import RESPONSE_GENERATOR
from app.models.schemas import MealCandidate, UserContext

logger = logging.getLogger(__name__)


class ResponseGeneratorAgent:
    """Generates the final conversational response."""

    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def generate(
        self,
        user_message: str,
        candidate: MealCandidate | None,
        user_context: UserContext,
        no_meal_reason: str | None = None,
    ) -> str:
        """Generate a natural language response."""
        if candidate is None:
            return no_meal_reason or "I couldn't find a suitable meal right now. Could you try different ingredients or criteria?"

        prompt = RESPONSE_GENERATOR.format(
            message=user_message,
            meal_name=candidate.name,
            ingredients=", ".join(candidate.ingredients),
            meal_type=candidate.meal_type,
            reason=candidate.reason,
            likes=", ".join(user_context.likes) or "none",
            allergies=", ".join(user_context.allergies) or "none",
        )

        response = await self._llm.chat_model.ainvoke(
            [
                SystemMessage(content="Generate a helpful meal suggestion response."),
                HumanMessage(content=prompt),
            ]
        )

        return response.content
