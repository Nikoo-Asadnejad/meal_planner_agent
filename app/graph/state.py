"""LangGraph state definition.

Uses TypedDict for LangGraph compatibility.
Each node reads/writes specific keys.
"""

from __future__ import annotations

from typing import Annotated, Any

from langgraph.graph import add_messages
from langgraph.graph.message import BaseMessage

from app.models.schemas import (
    MealCandidate,
    MealRequest,
    MealTypeClassification,
    MemoryUpdate,
    RecipeCandidate,
    UserContext,
    ValidationResult,
)
from app.models.enums import RequestRoute


class ConversationState(dict):
    """LangGraph state — extends dict for compatibility."""

    # Core identifiers
    user_id: str
    conversation_id: str

    # Conversation messages (short-term memory)
    messages: Annotated[list[BaseMessage], add_messages]

    # CAG context — always loaded
    user_context: UserContext | None

    # Classification results
    meal_classification: MealTypeClassification | None
    meal_request: MealRequest | None
    route: RequestRoute | None

    # Retrieval results
    retrieved_recipes: list[RecipeCandidate]
    meal_candidates: list[MealCandidate]

    # Validation results
    validation_result: ValidationResult | None

    # Memory updates to persist
    memory_updates: list[MemoryUpdate]

    # Final output
    final_response: str | None
    selected_meal: MealCandidate | None
