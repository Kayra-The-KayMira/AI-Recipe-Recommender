"""Flask backend for the AI Recipe Recommender.

This file connects the frontend (HTML/JS) with the recommendation algorithm (recommender.py).
Recipes are loaded from the real dataset in the dataset/ folder with data_loader.py.

API summary (details: docs/api_contract.md):
    GET  /api/health      -> is the server running?
    GET  /api/categories  -> category list for the filter
    POST /api/recommend   -> recipe recommendations based on ingredients
"""

import logging

from flask import Flask, jsonify, render_template, request

from data_loader import load_recipes
from recommender import recommend_recipes

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

MAX_INGREDIENTS = 50          # maximum number of ingredients per request
MAX_INGREDIENT_LENGTH = 60    # maximum length of one ingredient name
DEFAULT_LIMIT = 50            # how many recipes to return when no limit is given
MAX_LIMIT = 100               # highest limit a client may request
AI_POOL_SIZE = 100            # compute the AI score for this many best candidates
PAGE_LIMIT = 50               # maximum number of recipes shown on the home page

# Simple keyword lists used when a recipe has no tags in the dataset.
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
    """Used to return a clear error message to the client."""

    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def error_response(code, message, status):
    """Every error is returned in the same JSON format."""
    return jsonify({"error": {"code": code, "message": message}}), status


def _words(ingredient):
    return set(ingredient.lower().split())


def _tags(recipe):
    tags = recipe.get("tags")
    return set(tags) if isinstance(tags, (list, tuple, set)) else None


def is_vegetarian(recipe):
    """Is the recipe vegetarian? Uses the dataset tag if present, otherwise ingredient names."""
    tags = _tags(recipe)
    if tags is not None:
        return "vegetarian" in tags or "vegan" in tags
    return not any(_words(i) & MEAT_WORDS for i in recipe.get("ingredients", []))


def is_vegan(recipe):
    """Is the recipe vegan? Uses the dataset tag if present, otherwise ingredient names."""
    tags = _tags(recipe)
    if tags is not None:
        return "vegan" in tags
    if not is_vegetarian(recipe):
        return False
    return not any(
        _words(i) & ANIMAL_PRODUCT_WORDS for i in recipe.get("ingredients", [])
    )


def normalize_recipe(recipe):
    """Prepares a recipe for the API and the page.

    data_loader returns the cooking steps as a list; the page and the API expect a
    single text, so the steps are joined.
    """
    steps = recipe.get("instructions")
    if isinstance(steps, (list, tuple)):
        steps = " ".join(s.strip() for s in steps if isinstance(s, str) and s.strip())
    if not isinstance(steps, str):
        steps = ""
    prepared = dict(recipe)
    prepared["instructions"] = steps.strip()
    return prepared


def load_dataset():
    """Loads the real dataset with data_loader. Returns an empty list on failure."""
    try:
        raw = load_recipes()
    except (OSError, ValueError, KeyError, TypeError):
        logger.exception("Recipe dataset could not be loaded (check the dataset/ folder)")
        return []
    return [
        normalize_recipe(r)
        for r in raw
        if isinstance(r, dict) and r.get("name") and r.get("ingredients")
    ]


def parse_ingredients(value):
    """Validates the incoming ingredients and turns them into a clean list.

    Both ["egg", "cheese"] and "egg, cheese" are accepted.
    """
    if value is None:
        raise ApiError("missing_ingredients", "The 'ingredients' field is required.")

    if isinstance(value, str):
        value = value.split(",")

    if not isinstance(value, list):
        raise ApiError(
            "invalid_ingredients",
            "'ingredients' must be a list (or comma-separated text).",
        )

    cleaned = []
    for item in value:
        if not isinstance(item, str):
            raise ApiError(
                "invalid_ingredients", "Every ingredient must be text (a string)."
            )
        item = " ".join(item.split()).lower()
        if not item:
            continue
        if len(item) > MAX_INGREDIENT_LENGTH:
            raise ApiError(
                "invalid_ingredients",
                f"An ingredient name can have at most {MAX_INGREDIENT_LENGTH} characters.",
            )
        if item not in cleaned:
            cleaned.append(item)

    if not cleaned:
        raise ApiError("empty_ingredients", "Enter at least one ingredient.")

    if len(cleaned) > MAX_INGREDIENTS:
        raise ApiError(
            "too_many_ingredients",
            f"At most {MAX_INGREDIENTS} ingredients are allowed.",
        )

    return cleaned


def parse_max_time(value):
    """Validates max_cooking_time (returns None when empty)."""
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ApiError(
            "invalid_max_cooking_time",
            "'max_cooking_time' must be a number (minutes).",
        )
    if value <= 0:
        raise ApiError(
            "invalid_max_cooking_time",
            "'max_cooking_time' must be greater than zero.",
        )
    return value


def parse_limit(value):
    """Validates limit (returns the default when empty)."""
    if value is None:
        return DEFAULT_LIMIT
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApiError("invalid_limit", "'limit' must be an integer.")
    if not 1 <= value <= MAX_LIMIT:
        raise ApiError(
            "invalid_limit", f"'limit' must be between 1 and {MAX_LIMIT}."
        )
    return value


def parse_flag(data, name):
    """Validates true/false fields such as vegan and vegetarian."""
    value = data.get(name, False)
    if value is None:
        return False
    if not isinstance(value, bool):
        raise ApiError(f"invalid_{name}", f"'{name}' must be true or false.")
    return value


def format_recipe(recipe):
    """Picks the fields the frontend needs from the algorithm output."""
    return {
        "id": recipe.get("id"),
        "name": recipe.get("name"),
        "category": recipe.get("category"),
        "cuisine": recipe.get("cuisine"),
        "servings": recipe.get("servings"),
        "cooking_time": recipe.get("cooking_time"),  # null when unknown
        "summary": recipe.get("summary"),
        "instructions": recipe.get("instructions"),
        "ingredients": recipe.get("ingredients", []),
        "allergens": recipe.get("allergens", []),
        "tags": recipe.get("tags", []),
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

def create_app(recipes=None, use_ai=True, ai_pool_size=AI_POOL_SIZE):
    """Creates the Flask application.

    recipes      : a ready-made recipe list for tests (if None, dataset/ is read)
    use_ai       : if False the embedding model is not used (fast for tests)
    ai_pool_size : the AI score is computed only for this many best recipes
                   (if 0 or None it is computed for all matching recipes)
    """
    app = Flask(__name__)
    app.json.ensure_ascii = False  # keep non-ASCII characters readable

    if recipes is None:
        recipes = load_dataset()
    else:
        recipes = [normalize_recipe(r) for r in recipes]

    app.config["RECIPES"] = recipes
    app.config["USE_AI"] = use_ai
    app.config["AI_POOL_SIZE"] = ai_pool_size

    def get_recipes():
        data = app.config["RECIPES"]
        if not data:
            raise ApiError(
                "data_unavailable",
                "The recipe data could not be loaded. Check the dataset/ folder "
                "(en.jsonl and recipes.jsonl).",
                503,
            )
        return data

    def rank(ingredients, max_time, candidates, limit):
        """Runs the algorithm. Returns (ranked recipes, total matches)."""
        pool_size = app.config["AI_POOL_SIZE"]

        if not app.config["USE_AI"]:
            ranked = recommend_recipes(
                ingredients, max_cooking_time=max_time,
                recipes=candidates, use_ai=False,
            )
            return ranked, len(ranked)

        if not pool_size:
            ranked = recommend_recipes(
                ingredients, max_cooking_time=max_time,
                recipes=candidates, use_ai=True,
            )
            return ranked, len(ranked)

        # Stage 1: fast ranking (no model). Stage 2: the AI score is
        # computed only for the best candidates, so the first request stays fast.
        first = recommend_recipes(
            ingredients, max_cooking_time=max_time,
            recipes=candidates, use_ai=False,
        )
        if not first:
            return [], 0
        pool = first[:max(pool_size, limit)]
        ranked = recommend_recipes(
            ingredients, max_cooking_time=max_time,
            recipes=pool, use_ai=True,
        )
        return ranked, len(first)

    def run_recommendation(ingredients, max_time=None, category=None,
                           vegetarian=False, vegan=False, limit=DEFAULT_LIMIT):
        """Applies the filters and runs the algorithm. Returns (recipes, total)."""
        candidates = get_recipes()

        if category:
            known = {
                r["category"].lower(): r["category"]
                for r in candidates if r.get("category")
            }
            if category.strip().lower() not in known:
                raise ApiError(
                    "invalid_category",
                    "Unknown category. Valid categories: "
                    + ", ".join(sorted(known.values())),
                )
            candidates = [
                r for r in candidates
                if (r.get("category") or "").lower() == category.strip().lower()
            ]

        if vegan:
            candidates = [r for r in candidates if is_vegan(r)]
        elif vegetarian:
            candidates = [r for r in candidates if is_vegetarian(r)]

        if not candidates:
            return [], 0

        try:
            ranked, total = rank(ingredients, max_time, candidates, limit)
        except Exception:  # if the algorithm fails unexpectedly
            app.logger.exception("The recommendation algorithm failed")
            raise ApiError(
                "recommendation_failed",
                "An error occurred while computing recommendations.",
                500,
            )

        return [format_recipe(r) for r in ranked[:limit]], total

    # ----------------------------- Page ----------------------------------

    @app.route("/", methods=["GET", "POST"])
    def index():
        """Home page. When the form is submitted it computes and shows recommendations."""
        recipes_out = []
        ingredients_input = ""

        if request.method == "POST":
            ingredients_input = request.form.get("ingredients", "")
            try:
                ingredients = parse_ingredients(ingredients_input)
                recipes_out, _total = run_recommendation(
                    ingredients, limit=PAGE_LIMIT
                )
            except ApiError:
                recipes_out = []  # show no results for invalid input

        return render_template(
            "index.html",
            recipes=recipes_out,
            ingredients_input=ingredients_input,
        )

    # ------------------------------ API -----------------------------------

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "recipe_count": len(app.config["RECIPES"])})

    @app.get("/api/categories")
    def categories():
        cats = sorted({r["category"] for r in get_recipes() if r.get("category")})
        return jsonify({"categories": cats})

    @app.post("/api/recommend")
    def recommend():
        data = request.get_json(silent=True)
        if data is None:
            raise ApiError(
                "invalid_json",
                "The request body must be valid JSON "
                "(Content-Type: application/json).",
            )
        if not isinstance(data, dict):
            raise ApiError("invalid_json", "The JSON must be an object ({...}).")

        ingredients = parse_ingredients(data.get("ingredients"))
        max_time = parse_max_time(data.get("max_cooking_time"))
        limit = parse_limit(data.get("limit"))
        category = data.get("category")
        if category is not None and not isinstance(category, str):
            raise ApiError("invalid_category", "'category' must be text.")
        vegetarian = parse_flag(data, "vegetarian")
        vegan = parse_flag(data, "vegan")

        results, total = run_recommendation(
            ingredients,
            max_time=max_time,
            category=category or None,
            vegetarian=vegetarian,
            vegan=vegan,
            limit=limit,
        )
        return jsonify({"count": len(results), "total": total, "recipes": results})

    # --------------------------- Error handling ----------------------------

    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return error_response(err.code, err.message, err.status)

    @app.errorhandler(404)
    def handle_404(_err):
        return error_response("not_found", "This address does not exist.", 404)

    @app.errorhandler(405)
    def handle_405(_err):
        return error_response(
            "method_not_allowed", "This address does not support this request method.", 405
        )

    @app.errorhandler(500)
    def handle_500(_err):
        return error_response("server_error", "An unexpected server error occurred.", 500)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
