"""Recipe data ingestion pipeline.

Pipeline: recipes.json -> Pydantic validation -> normalize -> embed -> pgvector
"""

from __future__ import annotations

import json
import logging
import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Recipe
from app.db.repositories.recipe import RecipeRepository
from app.llm.embeddings import get_embedding_model
from app.rag.embeddings import create_searchable_text

logger = logging.getLogger(__name__)


class RecipeIngestionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = RecipeRepository(session)
        self._embeddings = get_embedding_model()

    async def ingest_from_json(self, file_path: str | Path) -> int:
        """Load recipes from a JSON file, embed, and store in PostgreSQL."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Recipe file not found: {path}")

        with open(path) as f:
            raw_recipes = json.load(f)

        count = 0
        for raw in raw_recipes:
            try:
                recipe = self._validate_and_normalize(raw)
                await self._embed_and_save(recipe)
                count += 1
            except Exception:
                logger.warning("Failed to ingest recipe: %s", raw.get("name", "unknown"))
                continue

        logger.info("Ingested %d recipes from %s", count, path)
        return count

    def _validate_and_normalize(self, raw: dict) -> dict:
        """Validate and normalize a raw recipe dict."""
        return {
            "name": raw["name"].strip(),
            "description": raw.get("description", "").strip(),
            "ingredients": [str(i).strip().lower() for i in raw.get("ingredients", [])],
            "meal_types": [str(m).strip().lower() for m in raw.get("meal_types", [])],
            "criteria": [str(c).strip().lower() for c in raw.get("criteria", [])],
            "cuisine": raw.get("cuisine", "").strip() or None,
            "instructions": [str(s).strip() for s in raw.get("instructions", [])],
        }

    async def _embed_and_save(self, recipe_data: dict) -> Recipe:
        """Generate embedding and persist the recipe."""
        searchable_text = create_searchable_text(recipe_data)
        embedding = await self._embeddings.aembed_query(searchable_text)

        recipe = Recipe(
            id=uuid.uuid4(),
            name=recipe_data["name"],
            description=recipe_data["description"],
            ingredients=recipe_data["ingredients"],
            meal_types=recipe_data["meal_types"],
            criteria=recipe_data["criteria"],
            cuisine=recipe_data["cuisine"],
            instructions=recipe_data["instructions"],
            embedding=embedding,
        )
        return await self._repo.save(recipe)
