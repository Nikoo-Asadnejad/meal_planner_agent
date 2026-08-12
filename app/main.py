from __future__ import annotations

import logging
import structlog

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.chat import router as chat_router
from app.api.schemas import HealthResponse
from app.config import settings
from app.db.session import init_db, close_db


# ── Logging setup ──────────────────────────────────────────────────────

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)


# ── Lifespan ───────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    logging.info("Starting MealMind...")
    await init_db()
    logging.info("Database initialized")
    yield
    await close_db()
    logging.info("MealMind shut down")


# ── App ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="MealMind",
    description="Agentic AI Meal Planner with RAG, CAG, Memory, and Tool Calling",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse()
