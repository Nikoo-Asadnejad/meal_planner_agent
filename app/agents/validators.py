"""Deterministic validators for allergy, dislike, and meal history.

These are CODE, not agents. Business rules are enforced deterministically.
The LLM provides advisory input; these validators are authoritative.
"""

from __future__ import annotations

import logging
import re
import uuid

from app.models.schemas import (
    AllergyValidation,
    DislikeValidation,
    MealCandidate,
    UserContext,
    ValidationResult,
)

logger = logging.getLogger(__name__)

# Simple synonym map for allergen normalization
ALLERGEN_SYNONYMS: dict[str, list[str]] = {
    "peanut": ["peanuts", "peanut butter", "peanut oil", "groundnut"],
    "shellfish": ["shrimp", "prawn", "crab", "lobster", "crayfish"],
    "tree nut": ["almonds", "walnuts", "cashews", "pecans", "pistachios", "hazelnuts"],
    "dairy": ["milk", "cheese", "butter", "cream", "yogurt", "whey"],
    "egg": ["eggs"],
    "gluten": ["wheat", "flour", "bread", "pasta", "barley", "rye"],
    "soy": ["soy sauce", "tofu", "soybean"],
    "fish": ["salmon", "tuna", "cod", "anchovy"],
}


def _normalize_ingredient(ingredient: str) -> str:
    """Normalize ingredient name for comparison."""
    return re.sub(r"[^\w\s]", "", ingredient).strip().lower()


def _expand_allergens(allergies: list[str]) -> set[str]:
    """Expand allergens to include all synonyms."""
    expanded = set()
    for allergy in allergies:
        normalized = _normalize_ingredient(allergy)
        expanded.add(normalized)
        # Check if this matches a known allergen key
        for key, synonyms in ALLERGEN_SYNONYMS.items():
            if normalized in synonyms or normalized == key:
                expanded.add(key)
                expanded.update(synonyms)
    return expanded


def validate_allergies(
    candidates: list[MealCandidate],
    allergies: list[str],
) -> AllergyValidation:
    """DETERMINISTIC allergy validation. This is authoritative, not advisory."""
    if not allergies:
        return AllergyValidation(safe=True)

    expanded = _expand_allergens(allergies)
    rejected_ids: list[str] = []
    reasons: list[str] = []

    for candidate in candidates:
        rid = str(candidate.recipe_id) if candidate.recipe_id else candidate.name
        for ingredient in candidate.ingredients:
            normalized = _normalize_ingredient(ingredient)
            if normalized in expanded:
                rejected_ids.append(rid)
                reasons.append(
                    f"{candidate.name} contains {ingredient} which conflicts with allergy"
                )
                break

    return AllergyValidation(
        safe=len(rejected_ids) == 0,
        rejected_recipe_ids=rejected_ids,
        reasons=reasons,
    )


def validate_dislikes(
    candidates: list[MealCandidate],
    dislikes: list[str],
) -> DislikeValidation:
    """DETERMINISTIC dislike validation."""
    if not dislikes:
        return DislikeValidation(acceptable=True)

    normalized_dislikes = {_normalize_ingredient(d) for d in dislikes}
    rejected_ids: list[str] = []
    reasons: list[str] = []

    for candidate in candidates:
        rid = str(candidate.recipe_id) if candidate.recipe_id else candidate.name
        for ingredient in candidate.ingredients:
            normalized = _normalize_ingredient(ingredient)
            if normalized in normalized_dislikes:
                rejected_ids.append(rid)
                reasons.append(
                    f"{candidate.name} contains {ingredient} which is disliked"
                )
                break

    return DislikeValidation(
        acceptable=len(rejected_ids) == 0,
        rejected_recipe_ids=rejected_ids,
        reasons=reasons,
    )


def validate_history(
    candidates: list[MealCandidate],
    recent_meals: list[str],
) -> list[str]:
    """DETERMINISTIC meal history validation."""
    if not recent_meals:
        return []

    recent_normalized = {_normalize_ingredient(m) for m in recent_meals}
    rejected_ids: list[str] = []

    for candidate in candidates:
        rid = str(candidate.recipe_id) if candidate.recipe_id else candidate.name
        if _normalize_ingredient(candidate.name) in recent_normalized:
            rejected_ids.append(rid)

    return rejected_ids


def apply_validations(
    candidates: list[MealCandidate],
    user_context: UserContext,
) -> ValidationResult:
    """Run all validators and produce the final filtered candidate list."""
    allergy_result = validate_allergies(candidates, user_context.allergies)
    dislike_result = validate_dislikes(candidates, user_context.dislikes)
    history_rejections = validate_history(candidates, user_context.recent_meals)

    rejected_all = set(allergy_result.rejected_recipe_ids)
    rejected_all.update(dislike_result.rejected_recipe_ids)
    rejected_all.update(history_rejections)

    safe_candidates = [
        c for c in candidates
        if str(c.recipe_id) not in rejected_all and c.name not in rejected_all
    ]

    return ValidationResult(
        safe=len(rejected_all) == 0 or len(safe_candidates) > 0,
        final_candidates=safe_candidates,
        allergy_rejections=allergy_result.rejected_recipe_ids,
        dislike_rejections=dislike_result.rejected_recipe_ids,
        history_rejections=history_rejections,
    )
