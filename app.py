"""
This file connects the frontend (HTML/JS) with the recommendation algorithm (recommender.py).
Recipes are loaded from the real dataset in the dataset/ folder with data_loader.py.

API summary (details: docs/api_contract.md):
    GET  /api/health      -> is the server running?
    GET  /api/categories  -> category list for the filter
    POST /api/recommend   -> recipe recommendations based on ingredients
"""

import logging
from pathlib import Path
import random
import re

from flask import Flask, current_app, jsonify, render_template, request, url_for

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
FEATURED_LIMIT = 8            # number of dishes shown in Today's Specials

RECIPE_IMAGES_DIR = "images/recipes"
CATEGORY_IMAGES_DIR = "images/categories"
DEFAULT_IMAGE_PATH = f"{CATEGORY_IMAGES_DIR}/default.jpg"

# Category fallback photos matched to the lowercase categories in dataset/recipes.jsonl.
CATEGORY_IMAGES = {
    "breakfast": f"{CATEGORY_IMAGES_DIR}/breakfast.jpg",
    "dessert": f"{CATEGORY_IMAGES_DIR}/dessert.jpg",
    "dinner": f"{CATEGORY_IMAGES_DIR}/dinner.jpg",
    "drink": f"{CATEGORY_IMAGES_DIR}/drink.jpg",
    "lunch": f"{CATEGORY_IMAGES_DIR}/lunch.jpg",
    "other": f"{CATEGORY_IMAGES_DIR}/other.jpg",
    "snack": f"{CATEGORY_IMAGES_DIR}/snack.jpg",
}

# Explicit mappings from dataset/en.jsonl recipe IDs to existing photos
# stored under static/images/recipes/.
RECIPE_IMAGES = {
    "plwb:13612": f"{RECIPE_IMAGES_DIR}/baked-potatoes.jpg",   # Stuffed baked potatoes
    "plwb:17002": f"{RECIPE_IMAGES_DIR}/cheese-omelette.jpg",  # Cheese and herb omelette
    "plwb:23477": f"{RECIPE_IMAGES_DIR}/chicken-rice.jpg",     # Baked rice with chicken and mushrooms
    "plwb:23609": f"{RECIPE_IMAGES_DIR}/chicken-salad.jpg",    # Layered chicken gyros salad
    "plwb:18065": f"{RECIPE_IMAGES_DIR}/fried-rice.jpg",       # Chinese stir-fried beef and rice
    "plwb:14998": f"{RECIPE_IMAGES_DIR}/fruit-salad.jpg",      # Tropical fruit salad
    "plwb:62522": f"{RECIPE_IMAGES_DIR}/garlic-bread.jpg",     # Garlic bread
    "plwb:56094": f"{RECIPE_IMAGES_DIR}/greek-salad.jpg",      # Greek salad (choriatiki)
    "plwb:56134": f"{RECIPE_IMAGES_DIR}/lentil-soup.jpg",      # Bulgarian lentil soup
    "plwb:12169": f"{RECIPE_IMAGES_DIR}/mashed-potatoes.jpg",  # Mashed potatoes with sauerkraut
    "plwb:1440": f"{RECIPE_IMAGES_DIR}/mushroom-pasta.jpg",    # Pasta with honey mushrooms
    "plwb:21802": f"{RECIPE_IMAGES_DIR}/pancakes.jpg",         # Thick yeast pancakes
    "plwb:1533": f"{RECIPE_IMAGES_DIR}/tomato-pasta.jpg",      # Pasta with tomato and sour cream sauce
    "plwb:20845": f"{RECIPE_IMAGES_DIR}/tomato-soup.jpg",      # Traditional tomato soup
    "plwb:15335": f"{RECIPE_IMAGES_DIR}/vegetable-soup.jpg",   # Creamy vegetable soup with dill
}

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


def _slugify_name(name):
    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")


def _safe_static_file_exists(relative_path):
    """Checks that a relative path stays inside static/ and points to a real file."""
    static_folder = current_app.static_folder
    if not static_folder or not relative_path:
        return False
    root = Path(static_folder).resolve()
    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return False
    return candidate.is_file()


def resolve_recipe_image(recipe):
    """Returns (image_url, is_category_fallback) for a recipe.

    Priority order:
    1. Explicit ``image`` field (http/https URL or existing file under static/).
    2. Explicit dataset ID mapping in RECIPE_IMAGES (when the file exists).
    3. Exact recipe-name slug match under static/images/recipes/<slug>.jpg.
    4. Category fallback under static/images/categories/<category>.jpg.
    5. Generic default fallback static/images/categories/default.jpg.
    """
    custom_image = recipe.get("image")
    if isinstance(custom_image, str):
        custom_image = custom_image.strip()
        if custom_image.startswith(("http://", "https://")):
            return custom_image, False
        if custom_image.startswith("/static/"):
            custom_image = custom_image[len("/static/"):]
        if custom_image and _safe_static_file_exists(custom_image):
            return url_for("static", filename=custom_image), False

    recipe_id = recipe.get("id")
    mapped_path = RECIPE_IMAGES.get(recipe_id) if recipe_id else None
    if mapped_path and _safe_static_file_exists(mapped_path):
        return url_for("static", filename=mapped_path), False

    name = recipe.get("name")
    if name:
        slug = _slugify_name(name)
        slug_path = f"{RECIPE_IMAGES_DIR}/{slug}.jpg"
        if slug and _safe_static_file_exists(slug_path):
            return url_for("static", filename=slug_path), False

    category = (recipe.get("category") or "").strip().lower()
    fallback_path = CATEGORY_IMAGES.get(category, DEFAULT_IMAGE_PATH)
    return url_for("static", filename=fallback_path), True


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
        _words(ingredient) & ANIMAL_PRODUCT_WORDS
        for ingredient in recipe.get("ingredients", [])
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


def format_recipe(recipe, image_info=None):
    """Picks the fields the frontend needs from the algorithm output."""
    if image_info is None:
        image_url, is_category_fallback = resolve_recipe_image(recipe)
    else:
        image_url, is_category_fallback = image_info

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
        "image_url": image_url,
        "is_category_fallback": is_category_fallback,
    }


def get_featured_recipes(recipes, limit=FEATURED_LIMIT):
    """Selects up to `limit` recipes that have their own custom photo."""
    pool = []
    for recipe in recipes:
        image_url, is_fallback = resolve_recipe_image(recipe)
        if not is_fallback:
            pool.append(format_recipe(recipe, image_info=(image_url, is_fallback)))

    if len(pool) <= limit:
        return pool
    return random.sample(pool, limit)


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

    # Load already-cleaned recipes.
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
        """Home page. Shows featured dishes initially, or results on form submit."""
        recipes_out = []
        featured_out = []
        ingredients_input = ""
        default_image_url = url_for("static", filename=DEFAULT_IMAGE_PATH)

        if request.method == "POST":

            ingredients_input = request.form.get(
                "ingredients",
                ""
            )

            try:
                ingredients = parse_ingredients(ingredients_input)
                recipes_out, _total = run_recommendation(
                    ingredients, limit=PAGE_LIMIT
                )
            except ApiError:
                recipes_out = []  # show no results for invalid input
        else:
            featured_out = get_featured_recipes(app.config["RECIPES"])

        return render_template(
            "index.html",
            recipes=recipes_out,
            featured_recipes=featured_out,
            ingredients_input=ingredients_input,
            default_image_url=default_image_url,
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
        cats = sorted({r["category"] for r in get_recipes() if r.get("category")})
        return jsonify({"categories": cats})

    @app.post("/api/recommend")
    def recommend():
        """Generate recipe recommendations."""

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
    def handle_api_error(error):
        return error_response(
            error.code,
            error.message,
            error.status
        )

    @app.errorhandler(404)
    def handle_404(_err):
        return error_response("not_found", "This address does not exist.", 404)

    @app.errorhandler(405)
    def handle_405(_error):
        return error_response(
            "method_not_allowed", "This address does not support this request method.", 405
        )

    @app.errorhandler(500)
    def handle_500(_err):
        return error_response("server_error", "An unexpected server error occurred.", 500)

    return app


# ---------------------------------------------------------------------------
# Application entry point
# ---------------------------------------------------------------------------

# Import used for handling JSON loading errors.
import json

app = create_app()


if __name__ == "__main__":
    app.run(debug=True)