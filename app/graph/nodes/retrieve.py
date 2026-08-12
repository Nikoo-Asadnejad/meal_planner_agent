"""Graph node: recipe retrieval.

Routes to the correct retrieval strategy based on the request route.
Delegates to RAGRetriever for semantic/exact/random search.
"""

from __future__ import annotations

import asyncio
import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.recipe import RecipeRepository
from app.llm.embeddings import get_embedding_model
from app.models.enums import RequestRoute
from app.models.schemas import MealCandidate, RecipeCandidate
from app.rag.query_builder import QueryBuilder
from app.tools.web_tools import WebSearchTool

logger = logging.getLogger(__name__)


async def retrieve_recipes(state: dict, session: AsyncSession) -> dict:
    """Retrieve recipe candidates based on the request route.

    This node handles all four retrieval paths:
    - EXACT_RECIPE_SEARCH: SQL name lookup
    - RAG_SEARCH: pgvector semantic search
    - WEB_SEARCH: External web search
    - RANDOM_RECIPE: Random DB selection
    """
    request = state.get("meal_request")
    route = state.get("route")
    user_context = state.get("user_context")
    user_id = uuid.UUID(state["user_id"]) if user_context is None else None

    if not request:
        logger.info("No meal request — skipping retrieval")
        return {"retrieved_recipes": []}

    # Get recent recipe IDs for filtering
    exclude_ids: list[uuid.UUID] = []
    if user_id:
        from app.db.repositories.meal_history import MealHistoryRepository
        history_repo = MealHistoryRepository(session)
        exclude_ids = await history_repo.get_recent_recipe_ids(user_id)

    repo = RecipeRepository(session)

    if route == RequestRoute.EXACT_RECIPE_SEARCH and request.recipe_name:
        recipes = await _exact_search(repo, request.recipe_name)
    elif route == RequestRoute.WEB_SEARCH:
        recipes = await _web_search(request)
    elif route == RequestRoute.RAG_SEARCH:
        recipes = await _semantic_search(repo, request, exclude_ids)
    else:
        recipes = await _random_search(repo, request, exclude_ids)

    logger.info("Retrieved %d recipe candidates (route=%s)", len(recipes), route)
    return {"retrieved_recipes": recipes}


async def _exact_search(repo: RecipeRepository, name: str) -> list[RecipeCandidate]:
    """SQL-based name lookup."""
    recipes = await repo.get_by_name(name)
    if not recipes:
        recipes = await repo.search_by_name_fuzzy(name)
    return [_to_candidate(r, 1.0) for r in recipes]


async def _semantic_search(
    repo: RecipeRepository,
    request,
    exclude_ids: list[uuid.UUID],
) -> list[RecipeCandidate]:
    """pgvector semantic search."""
    query_text = QueryBuilder.build_query_text(request)
    embeddings = get_embedding_model()
    query_embedding = await embeddings.aembed_query(query_text)

    recipes = await repo.semantic_search(
        query_embedding=query_embedding,
        meal_type=request.meal_type,
        exclude_recipe_ids=exclude_ids if exclude_ids else None,
    )
    return [_to_candidate(r, 1.0) for r in recipes]


async def _web_search(request) -> list[RecipeCandidate]:
    """Web search for new recipes."""
    tool = WebSearchTool()
    query_parts = request.ingredients + request.criteria
    query = " ".join(query_parts)
    web_recipes = await tool.search(query)

    candidates = []
    for wr in web_recipes:
        candidates.append(RecipeCandidate(
            recipe_id=uuid.uuid4(),
            name=wr.name,
            description=wr.description,
            ingredients=wr.ingredients,
            meal_types=[request.meal_type] if request.meal_type else ["dinner"],
            criteria=request.criteria,
            cuisine=None,
            instructions=wr.instructions,
            similarity_score=0.5,
        ))
    return candidates


async def _random_search(
    repo: RecipeRepository,
    request,
    exclude_ids: list[uuid.UUID],
) -> list[RecipeCandidate]:
    """Random recipe selection."""
    recipes = await repo.get_random(
        meal_type=request.meal_type,
        exclude_recipe_ids=exclude_ids if exclude_ids else None,
    )
    return [_to_candidate(r, 0.0) for r in recipes]


def _to_candidate(recipe, score: float) -> RecipeCandidate:
    """Convert ORM Recipe to RecipeCandidate."""
    return RecipeCandidate(
        recipe_id=recipe.id,
        name=recipe.name,
        description=recipe.description,
        ingredients=recipe.ingredients if isinstance(recipe.ingredients, list) else list(recipe.ingredients),
        meal_types=recipe.meal_types if isinstance(recipe.meal_types, list) else list(recipe.meal_types),
        criteria=recipe.criteria if isinstance(recipe.criteria, list) else list(recipe.criteria),
        cuisine=recipe.cuisine,
        instructions=recipe.instructions if isinstance(recipe.instructions, list) else list(recipe.instructions),
        similarity_score=score,
    )
