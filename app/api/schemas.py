from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: str
    conversation_id: str
    message: str


class MealInfo(BaseModel):
    id: str | None = None
    name: str


class ChatResponse(BaseModel):
    conversation_id: str
    message: str
    meal: MealInfo | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail


class ErrorDetail(BaseModel):
    code: str
    message: str


class HealthResponse(BaseModel):
    status: str = "ok"
