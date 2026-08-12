"""Pydantic domain models used across the application."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class MealRequest(BaseModel):
    meal_type: str | None = None
    ingredients: list[str] = Field(default_factory=list)
    criteria: list[str] = Field(default_factory=list)
    recipe_name: str | None = None
    description: str | None = None
    wants_new_recipe: bool = False


class MealTypeClassification(BaseModel):
    meal_type: Literal["breakfast", "lunch", "dinner", "pastry"]
    confidence: float = Field(ge=0.0, le=1.0)


class MemoryUpdate(BaseModel):
    type: Literal["like", "dislike", "allergy", "preference"]
    value: str
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str


class MealCandidate(BaseModel):
    recipe_id: UUID | None = None
    name: str
    ingredients: list[str] = Field(default_factory=list)
    meal_type: str
    reason: str
    source: Literal["database", "web"] = "database"
    score: float = 0.0
    cuisine: str | None = None
    instructions: list[str] | None = None
    description: str | None = None


class RecipeCandidate(BaseModel):
    recipe_id: UUID
    name: str
    description: str | None = None
    ingredients: list[str]
    meal_types: list[str]
    criteria: list[str]
    cuisine: str | None = None
    instructions: list[str]
    similarity_score: float = 0.0


class UserContext(BaseModel):
    allergies: list[str] = Field(default_factory=list)
    dislikes: list[str] = Field(default_factory=list)
    likes: list[str] = Field(default_factory=list)
    recent_meals: list[str] = Field(default_factory=list)


class Constraint(BaseModel):
    value: str
    severity: Literal["hard", "soft"]


class AllergyValidation(BaseModel):
    safe: bool = True
    rejected_recipe_ids: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)


class DislikeValidation(BaseModel):
    acceptable: bool = True
    rejected_recipe_ids: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)


class ValidationResult(BaseModel):
    safe: bool = True
    final_candidates: list[MealCandidate] = Field(default_factory=list)
    allergy_rejections: list[str] = Field(default_factory=list)
    dislike_rejections: list[str] = Field(default_factory=list)
    history_rejections: list[str] = Field(default_factory=list)


class NodeResult(BaseModel):
    success: bool
    data: Any | None = None
    error: str | None = None


class WebRecipe(BaseModel):
    name: str
    description: str
    ingredients: list[str]
    instructions: list[str]
    source_url: str
