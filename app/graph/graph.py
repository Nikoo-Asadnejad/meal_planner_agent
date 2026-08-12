"""LangGraph state graph builder.

Implements the multi-agent orchestration:

START → load_user_context → classify_request → extract_meal_request
  ├→ determine_route → retrieve_recipes → validate_candidates ─┐
  └→ extract_memory (parallel)                                    ├
                                                                    ▼
                                              persist_memory_and_meal
                                                                    │
                                              generate_response → END
"""

from __future__ import annotations

import logging
from typing import Any, TypedDict, Annotated

from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.classifier import RequestClassifier
from app.agents.meal_planner import MealPlannerAgent
from app.agents.memory_extractor_agent import MemoryExtractorAgent
from app.agents.response_generator import ResponseGeneratorAgent
from app.models.enums import RequestRoute
from app.models.schemas import (
    MealCandidate,
    MealRequest,
    MealTypeClassification,
    MemoryUpdate,
    RecipeCandidate,
    UserContext,
    ValidationResult,
)
from app.llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class GraphState(TypedDict):
    """LangGraph state schema."""
    user_id: str
    conversation_id: str
    messages: Annotated[list, add_messages]
    user_context: UserContext | None
    meal_classification: MealTypeClassification | None
    meal_request: MealRequest | None
    route: RequestRoute | None
    retrieved_recipes: list[RecipeCandidate]
    meal_candidates: list[MealCandidate]
    validation_result: ValidationResult | None
    memory_updates: list[MemoryUpdate]
    final_response: str | None
    selected_meal: MealCandidate | None


def build_graph(
    session: AsyncSession,
    llm: LLMProvider | None = None,
):
    """Build and compile the MealMind LangGraph.

    All nodes are async — LangGraph handles the event loop.
    """
    llm = llm or LLMProvider()
    classifier = RequestClassifier(llm)
    meal_planner = MealPlannerAgent(llm)
    memory_agent = MemoryExtractorAgent(llm)
    response_agent = ResponseGeneratorAgent(llm)

    # ── Node wrappers that inject dependencies ─────────────────────

    async def node_load_context(state: GraphState) -> dict:
        from app.graph.nodes.context import load_user_context_node
        return await load_user_context_node(state, session)

    async def node_classify(state: GraphState) -> dict:
        from app.graph.nodes.classify import classify_request as classify_fn
        return await classify_fn(state, classifier)

    async def node_extract_request(state: GraphState) -> dict:
        from app.graph.nodes.classify import extract_meal_request_node
        return await extract_meal_request_node(state, classifier)

    async def node_determine_route(state: GraphState) -> dict:
        from app.graph.nodes.classify import determine_route
        return await determine_route(state, classifier)

    async def node_extract_memory(state: GraphState) -> dict:
        from app.graph.nodes.memory_extract import extract_memory_updates
        return await extract_memory_updates(state, memory_agent)

    async def node_retrieve(state: GraphState) -> dict:
        from app.graph.nodes.retrieve import retrieve_recipes
        return await retrieve_recipes(state, session)

    async def node_validate(state: GraphState) -> dict:
        from app.graph.nodes.validate import validate_candidates
        return await validate_candidates(state, meal_planner)

    async def node_persist(state: GraphState) -> dict:
        from app.graph.nodes.persist import persist_memory_and_meal
        return await persist_memory_and_meal(state, session)

    async def node_respond(state: GraphState) -> dict:
        from app.graph.nodes.respond import generate_response
        return await generate_response(state, response_agent)

    # ── Conditional edge: route ────────────────────────────────────

    def route_after_determine(state: GraphState) -> str:
        """After determine_route, conditionally skip retrieval for chitchat."""
        route = state.get("route")
        if route == RequestRoute.CHITCHAT:
            return "persist_memory_and_meal"
        return "retrieve_recipes"

    # ── Build the graph ────────────────────────────────────────────

    graph = StateGraph(GraphState)

    # Nodes
    graph.add_node("load_user_context", node_load_context)
    graph.add_node("classify_request", node_classify)
    graph.add_node("extract_meal_request", node_extract_request)
    graph.add_node("determine_route", node_determine_route)
    graph.add_node("extract_memory", node_extract_memory)
    graph.add_node("retrieve_recipes", node_retrieve)
    graph.add_node("validate_candidates", node_validate)
    graph.add_node("persist_memory_and_meal", node_persist)
    graph.add_node("respond", node_respond)

    # Edges — sequential flow
    graph.add_edge(START, "load_user_context")
    graph.add_edge("load_user_context", "classify_request")
    graph.add_edge("classify_request", "extract_meal_request")

    # After extraction: fan-out to parallel branches
    graph.add_edge("extract_meal_request", "determine_route")
    graph.add_edge("extract_meal_request", "extract_memory")  # parallel

    # Conditional: skip retrieval for chitchat
    graph.add_conditional_edges(
        "determine_route",
        route_after_determine,
        {"retrieve_recipes": "retrieve_recipes", "persist_memory_and_meal": "persist_memory_and_meal"},
    )

    # Retrieval → validation
    graph.add_edge("retrieve_recipes", "validate_candidates")

    # Both branches merge at persist
    graph.add_edge("extract_memory", "persist_memory_and_meal")
    graph.add_edge("validate_candidates", "persist_memory_and_meal")

    # Final flow
    graph.add_edge("persist_memory_and_meal", "respond")
    graph.add_edge("respond", END)

    return graph.compile(checkpointer=MemorySaver())
