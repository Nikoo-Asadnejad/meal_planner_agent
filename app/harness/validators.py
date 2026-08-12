"""Output validators — validate structured outputs at harness boundaries."""

from __future__ import annotations

import logging
from typing import Any, Type, TypeVar

from pydantic import BaseModel, ValidationError

from app.models.schemas import NodeResult

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class OutputValidator:
    """Validates that LLM outputs conform to expected schemas."""

    @staticmethod
    def validate(data: Any, schema: Type[T]) -> NodeResult:
        """Validate data against a Pydantic schema."""
        try:
            if isinstance(data, dict):
                schema.model_validate(data)
            elif isinstance(data, str):
                schema.model_validate_json(data)
            else:
                schema.model_validate(data)
            return NodeResult(success=True, data=data)
        except ValidationError as e:
            logger.warning("Output validation failed: %s", e)
            return NodeResult(success=False, error=f"Schema validation failed: {e}")

    @staticmethod
    def validate_list(data: list[Any], schema: Type[T]) -> NodeResult:
        """Validate a list of items against a schema."""
        validated = []
        for item in data:
            try:
                if isinstance(item, dict):
                    validated.append(schema.model_validate(item))
                else:
                    validated.append(schema.model_validate(item))
            except ValidationError as e:
                logger.warning("List item validation failed: %s", e)
                continue
        return NodeResult(success=True, data=validated)
