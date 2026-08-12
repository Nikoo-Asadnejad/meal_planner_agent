"""Chat API endpoint — POST /api/v1/chat."""

from __future__ import annotations

import logging
import uuid
import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ChatRequest, ChatResponse, ErrorResponse, MealInfo
from app.db.session import get_session
from app.graph.graph import build_graph
from app.llm.provider import LLMProvider

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1")


@router.post(
    "/chat",
    response_model=ChatResponse,
    responses={500: {"model": ErrorResponse}},
)
async def chat(
    request: ChatRequest,
    session: AsyncSession = Depends(get_session),
) -> ChatResponse:
    """Main chat endpoint — processes a user message through the LangGraph."""
    start = time.monotonic()
    conversation_id = str(uuid.uuid4())

    try:
        # Validate UUIDs
        user_id = request.user_id
        conv_id = request.conversation_id

        # Build the graph
        graph = build_graph(session)

        # Build initial state
        from langchain_core.messages import HumanMessage

        initial_state = {
            "user_id": user_id,
            "conversation_id": conv_id,
            "messages": [HumanMessage(content=request.message)],
            "user_context": None,
            "meal_classification": None,
            "meal_request": None,
            "route": None,
            "retrieved_recipes": [],
            "meal_candidates": [],
            "validation_result": None,
            "memory_updates": [],
            "final_response": None,
            "selected_meal": None,
        }

        # Run the graph
        config = {"configurable": {"thread_id": conv_id}}
        result = await graph.ainvoke(initial_state, config)

        final_response = result.get("final_response", "I'm sorry, I couldn't process your request.")
        selected_meal = result.get("selected_meal")

        elapsed = time.monotonic() - start
        logger.info(
            "Chat request completed: user=%s conv=%s latency=%.2fs",
            user_id, conv_id, elapsed,
        )

        meal_info = None
        if selected_meal:
            meal_info = MealInfo(
                id=str(selected_meal.recipe_id) if selected_meal.recipe_id else None,
                name=selected_meal.name,
            )

        return ChatResponse(
            conversation_id=conv_id,
            message=final_response,
            meal=meal_info,
        )

    except Exception as e:
        elapsed = time.monotonic() - start
        logger.error(
            "Chat request failed: user=%s conv=%s error=%s latency=%.2fs",
            request.user_id, request.conversation_id, e, elapsed,
        )
        raise HTTPException(
            status_code=500,
            detail={"code": "MEAL_GENERATION_FAILED", "message": "I couldn't find a suitable meal right now."},
        )
