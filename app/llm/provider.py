"""LLM provider abstraction.

The architecture must not depend on Ollama specifically.
The model is injected through this abstraction.
"""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage

from app.config import settings


class LLMProvider:
    """Manages LLM instances for chat and structured output."""

    def __init__(self) -> None:
        self._chat_model: BaseChatModel | None = None
        self._structured_models: dict[str, BaseChatModel] = {}

    @property
    def chat_model(self) -> BaseChatModel:
        if self._chat_model is None:
            self._chat_model = self._create_chat_model()
        return self._chat_model

    def structured_model(self, name: str) -> BaseChatModel:
        """Return a model bound to structured output schema."""
        if name not in self._structured_models:
            self._structured_models[name] = self._create_chat_model()
        return self._structured_models[name]

    def _create_chat_model(self) -> BaseChatModel:
        from langchain_ollama import ChatOllama

        return ChatOllama(
            base_url=settings.ollama_base_url,
            model=settings.llm_model,
            temperature=0.1,
        )


def get_llm_provider() -> LLMProvider:
    return LLMProvider()
