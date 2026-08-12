"""CAG — Context-Augmented Generation.

For this project, CAG means certain high-priority user information
is deliberately loaded into context for every meal-planning request.

This is NOT semantic retrieval. It is deterministic context construction.
"""

from __future__ import annotations

import uuid

from app.models.schemas import UserContext


def build_cag_context(context: UserContext) -> str:
    """Construct the CAG context string injected into prompts.

    This is the always-loaded context for every meal-planning request.
    """
    sections = ["USER PROFILE CONTEXT"]

    if context.allergies:
        sections.append("\nAllergies (HARD CONSTRAINT):")
        for a in context.allergies:
            sections.append(f"- {a}")

    if context.dislikes:
        sections.append("\nDislikes (SOFT CONSTRAINT):")
        for d in context.dislikes:
            sections.append(f"- {d}")

    if context.likes:
        sections.append("\nStrong preferences:")
        for l in context.likes:
            sections.append(f"- {l}")

    if context.recent_meals:
        sections.append("\nRecently suggested (avoid repetition):")
        for m in context.recent_meals[:10]:
            sections.append(f"- {m}")

    return "\n".join(sections)
