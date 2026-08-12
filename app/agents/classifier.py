"""Request classification — meal type and routing."""

from __future__ import annotations

import json
import logging
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm.provider import LLMProvider
from app.llm.prompts import CLASSIFY_REQUEST, EXTRACT_MEAL_REQUEST, ROUTE_REQUEST
from app.models.schemas import MealRequest, MealTypeClassification
from app.models.enums import RequestRoute

logger = logging.getLogger(__name__)


class RequestClassifier:
    """Classifies meal type, extracts meal request, and determines routing."""

    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def classify_meal_type(self, message: str) -> MealTypeClassification:
        """Classify the meal type from a user message."""
        prompt = CLASSIFY_REQUEST.format(message=message)
        response = await self._llm.chat_model.ainvoke(
            [
                SystemMessage(content="Classify the meal type. Respond with JSON only."),
                HumanMessage(content=prompt),
            ]
        )
        return self._parse_classification(response.content)

    async def extract_meal_request(
        self,
        message: str,
        meal_type: str,
        conversation_context: str = "",
    ) -> MealRequest:
        """Extract a structured meal request from a user message."""
        prompt = EXTRACT_MEAL_REQUEST.format(
            message=message,
            meal_type=meal_type,
            conversation_context=conversation_context,
        )
        response = await self._llm.chat_model.ainvoke(
            [
                SystemMessage(content="Extract the meal request. Respond with JSON only."),
                HumanMessage(content=prompt),
            ]
        )
        return self._parse_meal_request(response.content)

    async def route_request(self, request: MealRequest) -> RequestRoute:
        """Determine the retrieval strategy based on the meal request."""
        prompt = ROUTE_REQUEST.format(request=request.model_dump_json())
        response = await self._llm.chat_model.ainvoke(
            [
                SystemMessage(content="Determine the retrieval route. Respond with JSON only."),
                HumanMessage(content=prompt),
            ]
        )
        return self._parse_route(response.content)

    def _parse_classification(self, content: str) -> MealTypeClassification:
        text = self._extract_json(content)
        data = json.loads(text)
        return MealTypeClassification(
            meal_type=data["meal_type"],
            confidence=float(data.get("confidence", 0.8)),
        )

    def _parse_meal_request(self, content: str) -> MealRequest:
        text = self._extract_json(content)
        data = json.loads(text)
        return MealRequest(
            meal_type=data.get("meal_type"),
            ingredients=data.get("ingredients", []),
            criteria=data.get("criteria", []),
            recipe_name=data.get("recipe_name"),
            description=data.get("description"),
            wants_new_recipe=data.get("wants_new_recipe", False),
        )

    def _parse_route(self, content: str) -> RequestRoute:
        text = self._extract_json(content)
        data = json.loads(text)
        return RequestRoute(data["route"])

    @staticmethod
    def _extract_json(content: str) -> str:
        json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
        text = json_match.group(1).strip() if json_match else content.strip()
        text = re.sub(r"^[^{]*", "", text)
        text = re.sub(r"[^}]*$", "", text)
        return text
