
"""
Flask backend for the AI Recipe Recommender.

Connects the frontend with the recipe recommendation system.
Loads cleaned recipes from recipes_cleaned.json.
"""

from flask import Flask, jsonify, render_template, request

from data_loader import load_cleaned_recipes
from recommender import recommend_recipes


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

MAX_INGREDIENTS = 50
MAX_INGREDIENT_LENGTH = 60

MEAT_WORDS = {
    "chicken", "beef", "meat", "pork", "lamb", "turkey", "ham", "bacon",
    "sausage", "fish", "tuna", "salmon", "shrimp", "anchovy", "anchovies",
}

ANIMAL_PRODUCT_WORDS = {
    "egg", "eggs", "cheese", "milk", "butter", "cream", "honey",
    "mayonnaise", "yogurt", "yoghurt", "gelatin",
}


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

class ApiError(Exception):
    """Custom API error."""

    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def error_response(code, message, status):
    """Return a consistent JSON error response."""

    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


def _words(ingredient):
    return set(ingredient.lower().split())


def is_vegetarian(recipe):
    """Return True if the recipe contains no meat or fish."""

    return not any(
        _words(ingredient) & MEAT_WORDS
        for ingredient in recipe.get("ingredients", [])
    )


def is_vegan(recipe):
    """Return True if the recipe contains no animal products."""

    if not is_vegetarian(recipe):
        return False

    return not any(
        _words(ingredient) & ANIMAL_PRODUCT_WORDS
        for ingredient in recipe.get("ingredients", [])
    )


def parse_ingredients(value):
    """Validate and normalize user-provided ingredients."""

    if value is None:
        raise ApiError(
            "missing_ingredients",
            "'ingredients' field is required."
        )

    if isinstance(value, str):
        value = value.split(",")

    if not isinstance(value, list):
        raise ApiError(
            "invalid_ingredients",
            "'ingredients' must be a list or comma-separated text."
        )

    cleaned = []

    for item in value:

        if not isinstance(item, str):
            raise ApiError(
                "invalid_ingredients",
                "Each ingredient must be a string."
            )

        item = " ".join(item.split()).lower()

        if not item:
            continue

        if len(item) > MAX_INGREDIENT_LENGTH:
            raise ApiError(
                "invalid_ingredients",
                f"An ingredient cannot exceed {MAX_INGREDIENT_LENGTH} characters."
            )

        if item not in cleaned:
            cleaned.append(item)

    if not cleaned:
        raise ApiError(
            "empty_ingredients",
            "At least one ingredient is required."
        )

    if len(cleaned) > MAX_INGREDIENTS:
        raise ApiError(
            "too_many_ingredients",
            f"Maximum {MAX_INGREDIENTS} ingredients are allowed."
        )

    return cleaned


def parse_max_time(value):
    """Validate maximum cooking time."""

    if value is None or value == "":
        return None

    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or value <= 0
    ):
        raise ApiError(
            "invalid_max_cooking_time",
            "'max_cooking_time' must be a positive number."
        )

    return value


def parse_flag(data, name):
    """Validate boolean filters."""

    value = data.get(name, False)

    if value is None:
        return False

    if not isinstance(value, bool):
        raise ApiError(
            f"invalid_{name}",
            f"'{name}' must be true or false."
        )

    return value


def format_recipe(recipe):
    """Format recommendation results for the frontend."""

    return {
        "id": recipe.get("id"),
        "name": recipe.get("name"),
        "category": recipe.get("category"),
        "servings": recipe.get("servings"),
        "cooking_time": recipe.get("cooking_time"),
        "instructions": recipe.get("instructions"),
        "ingredients": recipe.get("ingredients", []),
        "matching_ingredients": recipe.get("matching_ingredients", []),
        "missing_ingredients": recipe.get("missing_ingredients", []),
        "match_percentage": recipe.get("match_percentage"),
        "is_complete": recipe.get("is_complete"),
        "recommendation_score": recipe.get("recommendation_score"),
        "is_vegetarian": is_vegetarian(recipe),
        "is_vegan": is_vegan(recipe),
    }


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

def create_app(recipes=None, use_ai=True):
    """
    Create the Flask application.

    recipes:
        Optional recipe list for testing.
        If None, recipes_cleaned.json is loaded.

    use_ai:
        Enables or disables embedding similarity.
    """

    app = Flask(__name__)
    app.json.ensure_ascii = False

    # Load already-cleaned recipes.
    if recipes is None:
        try:
            recipes = load_cleaned_recipes()
        except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
            app.logger.exception("Could not load cleaned recipes.")
            recipes = []

    app.config["RECIPES"] = recipes
    app.config["USE_AI"] = use_ai

    def get_recipes():
        data = app.config["RECIPES"]

        if not data:
            raise ApiError(
                "data_unavailable",
                "Recipe data could not be loaded. "
                "Check recipes_cleaned.json.",
                503,
            )

        return data

    def run_recommendation(
        ingredients,
        max_time=None,
        category=None,
        vegetarian=False,
        vegan=False
    ):
        """Apply filters and run the recommendation algorithm."""

        candidates = get_recipes()

        if category:

            known = {
                recipe["category"].lower(): recipe["category"]
                for recipe in candidates
                if isinstance(recipe.get("category"), str)
            }

            if category.strip().lower() not in known:
                raise ApiError(
                    "invalid_category",
                    "Unknown category. Available categories: "
                    + ", ".join(sorted(known.values())),
                )

            candidates = [
                recipe for recipe in candidates
                if recipe.get("category", "").lower()
                == category.strip().lower()
            ]

        if vegan:
            candidates = [
                recipe for recipe in candidates
                if is_vegan(recipe)
            ]

        elif vegetarian:
            candidates = [
                recipe for recipe in candidates
                if is_vegetarian(recipe)
            ]

        if not candidates:
            return []

        try:
            results = recommend_recipes(
                ingredients,
                max_cooking_time=max_time,
                recipes=candidates,
                use_ai=app.config["USE_AI"],
            )

        except Exception:
            app.logger.exception("Recommendation algorithm failed.")

            raise ApiError(
                "recommendation_failed",
                "An error occurred while generating recommendations.",
                500,
            )

        return [
            format_recipe(recipe)
            for recipe in results
        ]

    # -----------------------------------------------------------------------
    # Main page
    # -----------------------------------------------------------------------

    @app.route("/", methods=["GET", "POST"])
    def index():
        """Render the main page."""

        recipes_out = []
        ingredients_input = ""

        if request.method == "POST":

            ingredients_input = request.form.get(
                "ingredients",
                ""
            )

            try:
                ingredients = parse_ingredients(
                    ingredients_input
                )

                recipes_out = run_recommendation(
                    ingredients
                )

            except ApiError:
                recipes_out = []

        return render_template(
            "index.html",
            recipes=recipes_out,
            ingredients_input=ingredients_input,
        )

    # -----------------------------------------------------------------------
    # API endpoints
    # -----------------------------------------------------------------------

    @app.get("/api/health")
    def health():
        """Check server status and loaded recipe count."""

        return jsonify({
            "status": "ok",
            "recipe_count": len(app.config["RECIPES"])
        })

    @app.get("/api/categories")
    def categories():
        """Return available recipe categories."""

        recipes = get_recipes()

        cats = sorted({
            recipe["category"]
            for recipe in recipes
            if isinstance(recipe.get("category"), str)
        })

        return jsonify({
            "categories": cats
        })

    @app.post("/api/recommend")
    def recommend():
        """Generate recipe recommendations."""

        data = request.get_json(silent=True)

        if data is None:
            raise ApiError(
                "invalid_json",
                "Request body must contain valid JSON."
            )

        if not isinstance(data, dict):
            raise ApiError(
                "invalid_json",
                "JSON body must be an object."
            )

        ingredients = parse_ingredients(
            data.get("ingredients")
        )

        max_time = parse_max_time(
            data.get("max_cooking_time")
        )

        category = data.get("category")

        if category is not None and not isinstance(category, str):
            raise ApiError(
                "invalid_category",
                "'category' must be a string."
            )

        vegetarian = parse_flag(data, "vegetarian")
        vegan = parse_flag(data, "vegan")

        results = run_recommendation(
            ingredients,
            max_time=max_time,
            category=category or None,
            vegetarian=vegetarian,
            vegan=vegan,
        )

        return jsonify({
            "count": len(results),
            "recipes": results
        })

    # -----------------------------------------------------------------------
    # Error handlers
    # -----------------------------------------------------------------------

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return error_response(
            error.code,
            error.message,
            error.status
        )

    @app.errorhandler(404)
    def handle_404(_error):
        return error_response(
            "not_found",
            "The requested endpoint does not exist.",
            404
        )

    @app.errorhandler(405)
    def handle_405(_error):
        return error_response(
            "method_not_allowed",
            "This endpoint does not support this request method.",
            405
        )

    @app.errorhandler(500)
    def handle_500(_error):
        return error_response(
            "server_error",
            "An unexpected server error occurred.",
            500
        )

    return app


# ---------------------------------------------------------------------------
# Application entry point
# ---------------------------------------------------------------------------

# Import used for handling JSON loading errors.
import json

app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
