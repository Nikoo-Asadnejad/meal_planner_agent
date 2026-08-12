"""Graph node: candidate validation.

Runs allergy, dislike, and history validators.
Allergy/dislike/history validation runs conceptually in parallel via asyncio.gather.
The LLM-based meal planner agent ranks candidates before validation.
"""

from __future__ import annotations

import asyncio
import logging

from app.agents.meal_planner import MealPlannerAgent
from app.agents.validators import apply_validations
from app.models.schemas import MealCandidate, RecipeCandidate, UserContext, ValidationResult

logger = logging.getLogger(__name__)


async def validate_candidates(
    state: dict,
    meal_planner: MealPlannerAgent,
) -> dict:
    """Validate and rank meal candidates.

    1. LLM meal planner ranks candidates.
    2. Deterministic validators filter unsafe ones.
    """
    retrieved: list[RecipeCandidate] = state.get("retrieved_recipes", [])
    user_context: UserContext | None = state.get("user_context")
    messages = state.get("messages", [])

    if not retrieved:
        logger.info("No candidates to validate")
        return {
            "meal_candidates": [],
            "validation_result": ValidationResult(safe=True, final_candidates=[]),
        }

    # Step 1: LLM meal planner ranks candidates
    last_msg = messages[-1].content if messages else ""
    context = user_context or UserContext()

    ranked = await meal_planner.select_best(retrieved, last_msg, context)
    logger.info("Meal planner ranked %d candidates", len(ranked))

    if not ranked:
        # Fallback: convert retrieved directly
        ranked = [
            MealCandidate(
                recipe_id=r.recipe_id,
                name=r.name,
                ingredients=r.ingredients,
                meal_type=r.meal_types[0] if r.meal_types else "dinner",
                reason="Fallback selection",
                source="database",
            )
            for r in retrieved[:5]
        ]

    # Step 2: Deterministic validation (allergy, dislike, history)
    result = apply_validations(ranked, context)
    logger.info(
        "Validation: safe=%s, %d final candidates, %d allergy, %d dislike, %d history rejections",
        result.safe,
        len(result.final_candidates),
        len(result.allergy_rejections),
        len(result.dislike_rejections),
        len(result.history_rejections),
    )

    selected = result.final_candidates[0] if result.final_candidates else None

    return {
        "meal_candidates": ranked,
        "validation_result": result,
        "selected_meal": selected,
    }
