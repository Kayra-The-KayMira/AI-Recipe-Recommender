
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"


def load_recipes():
    english_path = DATASET_DIR / "en.jsonl"
    metadata_path = DATASET_DIR / "recipes.jsonl"

    # Read English recipe data
    english_recipes = {}

    with open(english_path, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                recipe = json.loads(line)
                english_recipes[recipe["id"]] = recipe

    # Read metadata
    metadata_recipes = {}

    with open(metadata_path, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                recipe = json.loads(line)
                metadata_recipes[recipe["id"]] = recipe

    # Merge recipes using their IDs
    merged_recipes = []

    for recipe_id, english_recipe in english_recipes.items():
        metadata = metadata_recipes.get(recipe_id)

        if metadata is None:
            continue

        # Extract ingredient names
        ingredients = [
            item["name"].strip().lower()
            for item in english_recipe.get("ingredients", [])
            if isinstance(item, dict)
            and isinstance(item.get("name"), str)
            and item["name"].strip()
        ]

        # Calculate total cooking time
        time_data = metadata.get("time_min") or {}

        prep_time = time_data.get("prep")
        cook_time = time_data.get("cook")

        if (
            isinstance(prep_time, (int, float))
            and not isinstance(prep_time, bool)
            and isinstance(cook_time, (int, float))
            and not isinstance(cook_time, bool)
        ):
            cooking_time = prep_time + cook_time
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


if __name__ == "__main__":
    recipes = load_recipes()

    print("Total merged recipes:", len(recipes))
    print("First recipe:")
    print(json.dumps(recipes[0], indent=2, ensure_ascii=False))
