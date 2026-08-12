from enum import Enum


class MealType(str, Enum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    PASTRY = "pastry"


class PreferenceType(str, Enum):
    LIKE = "like"
    DISLIKE = "dislike"
    ALLERGY = "allergy"
    PREFERENCE = "preference"


class RequestRoute(str, Enum):
    EXACT_RECIPE_SEARCH = "exact_recipe_search"
    RAG_SEARCH = "rag_search"
    WEB_SEARCH = "web_search"
    RANDOM_RECIPE = "random_recipe"
    CHITCHAT = "chitchat"


class Severity(str, Enum):
    HARD = "hard"
    SOFT = "soft"
