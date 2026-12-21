
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"

ENGLISH_FILE = DATASET_DIR / "en.jsonl"
METADATA_FILE = DATASET_DIR / "recipes.jsonl"
CLEANED_FILE = BASE_DIR / "recipes_cleaned.json"


def load_jsonl(file_path):
    """Load JSONL records safely."""

    records = {}

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset file not found: {file_path}"
        )

    with open(file_path, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                recipe = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON at line {line_number} "
                    f"in {file_path.name}"
                ) from error

            if not isinstance(recipe, dict):
                continue

            recipe_id = recipe.get("id")

            if recipe_id is not None:
                records[recipe_id] = recipe

    return records


def load_recipes():
    """
    Load and merge raw English recipes with metadata.

    This function is used by data_processing.py.
    """

    english_recipes = load_jsonl(ENGLISH_FILE)
    metadata_recipes = load_jsonl(METADATA_FILE)

    merged_recipes = []

    for recipe_id, english_recipe in english_recipes.items():

        metadata = metadata_recipes.get(recipe_id)

        if metadata is None:
            continue

        ingredients = []

        for item in english_recipe.get("ingredients", []):

            if isinstance(item, dict):
                ingredient = item.get("name", "")
            elif isinstance(item, str):
                ingredient = item
            else:
                continue

            if isinstance(ingredient, str) and ingredient.strip():
                cleaned_ingredient = ingredient.strip().lower()

                if cleaned_ingredient not in ingredients:
                    ingredients.append(cleaned_ingredient)

        time_data = metadata.get("time_min") or {}

        if not isinstance(time_data, dict):
            time_data = {}

        prep_time = time_data.get("prep")
        cook_time = time_data.get("cook")

        valid_prep = (
            isinstance(prep_time, (int, float))
            and not isinstance(prep_time, bool)
            and prep_time >= 0
        )

        valid_cook = (
            isinstance(cook_time, (int, float))
            and not isinstance(cook_time, bool)
            and cook_time >= 0
        )

        if valid_prep and valid_cook:
            cooking_time = prep_time + cook_time
            if cooking_time <= 0:
                cooking_time = None
        else:
            cooking_time = None

        merged_recipe = {
            "id": recipe_id,
            "name": english_recipe.get("name", ""),
            "ingredients": ingredients,
            "instructions": english_recipe.get("steps", []),
            "summary": english_recipe.get("summary", ""),
            "cooking_time": cooking_time,
            "category": metadata.get("category"),
            "cuisine": metadata.get("cuisine"),
            "servings": metadata.get("servings"),
            "allergens": metadata.get("allergens", []),
            "tags": metadata.get("tags", [])
        }

        merged_recipes.append(merged_recipe)

    return merged_recipes


def load_cleaned_recipes():
    """
    Load the processed recipe dataset.

    This function should be used by the application.
    """

    if not CLEANED_FILE.exists():
        raise FileNotFoundError(
            "recipes_cleaned.json not found. "
            "Run 'python data_processing.py' first."
        )

    with open(CLEANED_FILE, "r", encoding="utf-8") as file:
        recipes = json.load(file)

    if not isinstance(recipes, list):
        raise ValueError(
            "recipes_cleaned.json must contain a JSON list."
        )

    return recipes


if __name__ == "__main__":

    raw_recipes = load_recipes()
    print("Raw merged recipes:", len(raw_recipes))

    cleaned_recipes = load_cleaned_recipes()
    print("Cleaned recipes:", len(cleaned_recipes))

    if cleaned_recipes:
        print("\nFirst cleaned recipe:")
        print(
            json.dumps(
                cleaned_recipes[0],
                indent=2,
                ensure_ascii=False
            )
        )
