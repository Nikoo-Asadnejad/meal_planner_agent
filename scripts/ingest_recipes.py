"""Ingest recipes from JSON into PostgreSQL with embeddings.

Usage:
    python scripts/ingest_recipes.py [--file data/recipes.json]
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import settings
from app.db.session import async_session_factory
from app.rag.ingestion import RecipeIngestionService

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


async def main(file_path: str) -> None:
    logger.info("Starting recipe ingestion from %s", file_path)

    async with async_session_factory() as session:
        service = RecipeIngestionService(session)
        count = await service.ingest_from_json(file_path)
        await session.commit()
        logger.info("Ingestion complete: %d recipes", count)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest recipes into MealMind")
    parser.add_argument("--file", default="data/recipes.json", help="Path to recipes JSON file")
    args = parser.parse_args()

    asyncio.run(main(args.file))
