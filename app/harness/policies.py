"""Harness policies — rules that govern agent behavior.

The harness enforces:
1. Structured outputs only
2. No unsafe recipes (allergy violations)
3. No direct DB access by LLM
4. No uncontrolled web browsing
5. No infinite agent loops
6. Validate every tool result
7. Validate final response
"""

from __future__ import annotations

from app.config import settings
from app.models.schemas import NodeResult


class HarnessPolicy:
    """Central policy enforcement for the agent harness."""

    def __init__(self) -> None:
        self._max_iterations = settings.max_agent_iterations
        self._iteration_count = 0

    def check_iteration_limit(self) -> NodeResult:
        """Check if the agent has exceeded its iteration limit."""
        self._iteration_count += 1
        if self._iteration_count > self._max_iterations:
            return NodeResult(
                success=False,
                error=f"Agent exceeded max iterations ({self._max_iterations})",
            )
        return NodeResult(success=True)

    def validate_response_references_validated_candidate(
        self, response: str, candidate_name: str | None
    ) -> NodeResult:
        """Ensure the response references a validated candidate (Rule 7)."""
        if not candidate_name:
            return NodeResult(
                success=False,
                error="Response must reference a validated meal candidate",
            )
        if candidate_name.lower() not in response.lower():
            return NodeResult(
                success=False,
                error=f"Response does not reference the validated candidate: {candidate_name}",
            )
        return NodeResult(success=True)

    def reset(self) -> None:
        """Reset iteration counter for a new graph run."""
        self._iteration_count = 0
