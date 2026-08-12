"""Meal Planner Agent — ranks and selects the best meal candidates."""

from __future__ import annotations

import json
import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm.provider import LLMProvider
from app.llm.prompts import MEAL_PLANNER
from app.models.schemas import MealCandidate, RecipeCandidate, UserContext

logger = logging.getLogger(__name__)


class MealPlannerAgent:
    """Selects the best meal candidate from retrieved recipes."""

    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def select_best(
        self,
        candidates: list[RecipeCandidate],
        request_str: str,
        user_context: UserContext,
    ) -> list[MealCandidate]:
        """Use LLM to rank and select the best meal candidates."""
        if not candidates:
            return []

        candidates_text = "\n".join(
            f"- {c.name} (id={c.recipe_id}): ingredients={c.ingredients}, types={c.meal_types}, criteria={c.criteria}"
            for c in candidates
        )

        prompt = MEAL_PLANNER.format(
            request=request_str,
            likes=", ".join(user_context.likes) or "none",
            dislikes=", ".join(user_context.dislikes) or "none",
            allergies=", ".join(user_context.allergies) or "none",
            recent_meals=", ".join(user_context.recent_meals) or "none",
            candidates=candidates_text,
        )

        response = await self._llm.chat_model.ainvoke(
            [
                SystemMessage(content="Rank meal candidates. Respond with JSON only."),
                HumanMessage(content=prompt),
            ]
        )

        try:
            return self._parse_response(response.content, candidates)
        except Exception as e:
            logger.warning("Failed to parse meal planner response: %s", e)
            return self._fallback_selection(candidates)

    def _parse_response(
        self, content: str, raw_candidates: list[RecipeCandidate]
    ) -> list[MealCandidate]:
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
        text = json_match.group(1).strip() if json_match else content.strip()
        text = re.sub(r"^[^{]*", "", text)
        text = re.sub(r"[^}]*$", "", text)
        data = json.loads(text)

        result = []
        for item in data.get("candidates", []):
            rid = item.get("recipe_id")
            if rid:
                try:
                    from uuid import UUID as UUIDType
                    rid = UUIDType(rid)
                except (ValueError, TypeError):
                    rid = None

            result.append(MealCandidate(
                recipe_id=rid,
                name=item["name"],
                ingredients=item.get("ingredients", []),
                meal_type=item.get("meal_type", "dinner"),
                reason=item.get("reason", ""),
                source="database",
            ))
        return result

    @staticmethod
    def _fallback_selection(candidates: list[RecipeCandidate]) -> list[MealCandidate]:
        """Deterministic fallback if LLM parsing fails."""
        best = candidates[0] if candidates else None
        if not best:
            return []
        return [
            MealCandidate(
                recipe_id=best.recipe_id,
                name=best.name,
                ingredients=best.ingredients,
                meal_type=best.meal_types[0] if best.meal_types else "dinner",
                reason="Top candidate by retrieval score",
                source="database",
            )
        ]
