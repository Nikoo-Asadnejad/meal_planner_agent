"""Graph node: generate the final response.

Uses the ResponseGeneratorAgent.
"""

from __future__ import annotations

import logging

from langchain_core.messages import AIMessage

from app.agents.response_generator import ResponseGeneratorAgent
from app.models.schemas import UserContext

logger = logging.getLogger(__name__)


async def generate_response(
    state: dict,
    response_agent: ResponseGeneratorAgent,
) -> dict:
    """Generate the final natural language response."""
    messages = state.get("messages", [])
    selected_meal = state.get("selected_meal")
    user_context: UserContext | None = state.get("user_context")
    validation_result = state.get("validation_result")

    # Get the last user message
    last_user_msg = ""
    for msg in reversed(messages):
        from langchain_core.messages import HumanMessage
        if isinstance(msg, HumanMessage):
            last_user_msg = msg.content
            break

    context = user_context or UserContext()

    # Determine no-meal reason
    no_meal_reason = None
    if validation_result and not validation_result.final_candidates:
        if validation_result.allergy_rejections:
            no_meal_reason = "I couldn't find a suitable meal that matches your requirements while avoiding your allergens."
        elif validation_result.dislike_rejections:
            no_meal_reason = "All matching recipes contain ingredients you dislike. Could you try different criteria?"
        elif validation_result.history_rejections:
            no_meal_reason = "I've recently suggested all matching meals. Try different ingredients or check back later!"
        else:
            no_meal_reason = "I couldn't find any recipes matching your criteria. Try different ingredients or meal types."

    response = await response_agent.generate(
        user_message=last_user_msg,
        candidate=selected_meal,
        user_context=context,
        no_meal_reason=no_meal_reason,
    )

    logger.info("Generated response (%d chars)", len(response))

    return {
        "final_response": response,
        "messages": [AIMessage(content=response)],
    }
