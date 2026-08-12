"""Graph nodes: request classification, extraction, and routing.

Delegates to the RequestClassifier agent.
"""

from __future__ import annotations

import logging

from langchain_core.messages import HumanMessage

from app.agents.classifier import RequestClassifier
from app.models.enums import RequestRoute
from app.models.schemas import MealTypeClassification

logger = logging.getLogger(__name__)


async def classify_request(state: dict, classifier: RequestClassifier) -> dict:
    """Classify the meal type from the user message."""
    messages = state.get("messages", [])
    if not messages:
        return {"meal_classification": MealTypeClassification(meal_type="dinner", confidence=0.5)}

    last_msg = ""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            last_msg = msg.content
            break

    classification = await classifier.classify_meal_type(last_msg)
    logger.info("Meal type: %s (confidence: %.2f)", classification.meal_type, classification.confidence)
    return {"meal_classification": classification}


async def extract_meal_request_node(state: dict, classifier: RequestClassifier) -> dict:
    """Extract structured meal request from the user message."""
    messages = state.get("messages", [])
    classification = state.get("meal_classification")
    meal_type = classification.meal_type if classification else "dinner"

    last_msg = ""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            last_msg = msg.content
            break

    # Build conversation context from recent messages
    context_parts = []
    for msg in messages[-6:]:
        role = "User" if isinstance(msg, HumanMessage) else "Assistant"
        context_parts.append(f"{role}: {msg.content[:200]}")
    conversation_context = "\n".join(context_parts)

    request = await classifier.extract_meal_request(last_msg, meal_type, conversation_context)
    logger.info("Extracted request: ingredients=%s, criteria=%s", request.ingredients, request.criteria)
    return {"meal_request": request}


def route_request_node(state: dict) -> str:
    """Conditional edge router — returns the next node name."""
    request = state.get("meal_request")
    route = state.get("route")

    if route is None and request:
        # Deterministic fallback routing
        if request.recipe_name:
            route = RequestRoute.EXACT_RECIPE_SEARCH
        elif request.wants_new_recipe:
            route = RequestRoute.WEB_SEARCH
        elif request.ingredients or request.description or request.criteria:
            route = RequestRoute.RAG_SEARCH
        else:
            route = RequestRoute.RANDOM_RECIPE

    if route is None:
        return "respond"

    routing_map = {
        RequestRoute.EXACT_RECIPE_SEARCH: "retrieve_recipes",
        RequestRoute.RAG_SEARCH: "retrieve_recipes",
        RequestRoute.WEB_SEARCH: "retrieve_recipes",
        RequestRoute.RANDOM_RECIPE: "retrieve_recipes",
        RequestRoute.CHITCHAT: "respond",
    }

    next_node = routing_map.get(route, "respond")
    logger.info("Routing: %s -> %s", route, next_node)
    return next_node


async def determine_route(state: dict, classifier: RequestClassifier) -> dict:
    """Use LLM to determine the retrieval route."""
    request = state.get("meal_request")
    if not request:
        return {"route": RequestRoute.CHITCHAT}

    route = await classifier.route_request(request)
    logger.info("Determined route: %s", route)
    return {"route": route}
