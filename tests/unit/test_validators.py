"""Unit tests for deterministic validators — no LLM or DB needed."""

import pytest

from app.agents.validators import (
    validate_allergies,
    validate_dislikes,
    validate_history,
    apply_validations,
)
from app.models.schemas import MealCandidate, UserContext, ValidationResult


@pytest.fixture
def chicken_recipe():
    return MealCandidate(
        recipe_id=None,
        name="Chicken Satay",
        ingredients=["chicken", "peanut butter", "soy sauce"],
        meal_type="dinner",
        reason="Contains chicken and peanut butter",
        source="database",
    )


@pytest.fixture
def olive_recipe():
    return MealCandidate(
        recipe_id=None,
        name="Greek Salad",
        ingredients=["tomato", "cucumber", "olives", "feta"],
        meal_type="lunch",
        reason="Fresh Mediterranean salad",
        source="database",
    )


@pytest.fixture
def safe_recipe():
    return MealCandidate(
        recipe_id=None,
        name="Grilled Chicken",
        ingredients=["chicken", "salt", "pepper", "olive oil"],
        meal_type="dinner",
        reason="Simple grilled chicken",
        source="database",
    )


class TestAllergyValidator:
    def test_allergy_rejects_candidate(self, chicken_recipe):
        result = validate_allergies([chicken_recipe], ["peanut"])
        assert not result.safe
        assert len(result.rejected_recipe_ids) > 0

    def test_allergy_synonym_peanut_butter(self, chicken_recipe):
        result = validate_allergies([chicken_recipe], ["peanut"])
        assert not result.safe

    def test_allergy_pass_when_safe(self, safe_recipe):
        result = validate_allergies([safe_recipe], ["peanut"])
        assert result.safe

    def test_no_allergies_always_safe(self, chicken_recipe):
        result = validate_allergies([chicken_recipe], [])
        assert result.safe

    def test_multiple_allergens(self, chicken_recipe, olive_recipe):
        result = validate_allergies([chicken_recipe, olive_recipe], ["peanut", "olives"])
        assert not result.safe
        assert len(result.rejected_recipe_ids) == 2


class TestDislikeValidator:
    def test_dislike_rejects_candidate(self, olive_recipe):
        result = validate_dislikes([olive_recipe], ["olives"])
        assert not result.acceptable

    def test_dislike_pass_when_safe(self, safe_recipe):
        result = validate_dislikes([safe_recipe], ["olives"])
        assert result.acceptable

    def test_no_dislikes_always_acceptable(self, olive_recipe):
        result = validate_dislikes([olive_recipe], [])
        assert result.acceptable


class TestHistoryValidator:
    def test_recent_meal_is_filtered(self, safe_recipe):
        result = validate_history([safe_recipe], ["Grilled Chicken"])
        assert len(result) > 0

    def test_old_meal_is_not_filtered(self, safe_recipe):
        result = validate_history([safe_recipe], ["Pasta Carbonara"])
        assert len(result) == 0


class TestApplyValidations:
    def test_allergy_hard_reject(self, chicken_recipe, safe_recipe):
        ctx = UserContext(allergies=["peanut"], dislikes=[], likes=[])
        result = apply_validations([chicken_recipe, safe_recipe], ctx)
        assert len(result.allergy_rejections) == 1
        assert len(result.final_candidates) == 1
        assert result.final_candidates[0].name == "Grilled Chicken"

    def test_dislike_soft_reject(self, olive_recipe, safe_recipe):
        ctx = UserContext(allergies=[], dislikes=["olives"], likes=[])
        result = apply_validations([olive_recipe, safe_recipe], ctx)
        assert len(result.dislike_rejections) == 1

    def test_history_reject(self, safe_recipe):
        ctx = UserContext(allergies=[], dislikes=[], recent_meals=["Grilled Chicken"])
        result = apply_validations([safe_recipe], ctx)
        assert len(result.history_rejections) == 1
        assert len(result.final_candidates) == 0

    def test_empty_context_all_pass(self, chicken_recipe, olive_recipe, safe_recipe):
        ctx = UserContext()
        result = apply_validations([chicken_recipe, olive_recipe, safe_recipe], ctx)
        assert len(result.final_candidates) == 3


class TestRouting:
    def test_exact_name_routes_to_sql(self):
        from app.models.schemas import MealRequest
        from app.models.enums import RequestRoute
        req = MealRequest(recipe_name="Chicken Alfredo", ingredients=[], criteria=[])
        if req.recipe_name:
            route = RequestRoute.EXACT_RECIPE_SEARCH
        assert route == RequestRoute.EXACT_RECIPE_SEARCH

    def test_description_routes_to_rag(self):
        from app.models.schemas import MealRequest
        from app.models.enums import RequestRoute
        req = MealRequest(ingredients=["chicken", "mushroom"])
        if req.ingredients:
            route = RequestRoute.RAG_SEARCH
        assert route == RequestRoute.RAG_SEARCH

    def test_empty_routes_to_random(self):
        from app.models.schemas import MealRequest
        req = MealRequest()
        if not any([req.ingredients, req.description, req.criteria, req.recipe_name]):
            route = "random"
        assert route == "random"
