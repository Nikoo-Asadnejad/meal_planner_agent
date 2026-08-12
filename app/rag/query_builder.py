"""Construct embedding query text from a MealRequest."""

from app.models.schemas import MealRequest


class QueryBuilder:
    @staticmethod
    def build_query_text(request: MealRequest) -> str:
        """Build a text representation for embedding the user's query."""
        parts = []

        if request.ingredients:
            parts.append(f"Ingredients: {', '.join(request.ingredients)}")

        if request.criteria:
            parts.append(f"Criteria: {', '.join(request.criteria)}")

        if request.meal_type:
            parts.append(f"Meal type: {request.meal_type}")

        if request.description:
            parts.append(request.description)

        return "\n".join(parts)

    @staticmethod
    def needs_embedding(request: MealRequest) -> bool:
        """Determine if the request warrants vector search."""
        return bool(request.ingredients or request.criteria or request.description)
