
import json
from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"

ENGLISH_FILE = DATASET_DIR / "en.jsonl"
METADATA_FILE = DATASET_DIR / "recipes.jsonl"

OUTPUT_FILE = BASE_DIR / "recipes_converted.json"


def load_jsonl(file_path):
    """Load records from a JSONL file."""

    records = []

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):

                if not line.strip():
                    continue

                try:
                    record = json.loads(line)

                    if isinstance(record, dict):
                        records.append(record)

                except json.JSONDecodeError:
                    print(
                        f"Invalid JSON at line {line_number}: "
                        f"{file_path.name}"
                    )

    except FileNotFoundError:
        print(f"Error: File not found: {file_path}")
        return []

    return records


def match_recipes():
    """Match English recipes with their metadata using recipe IDs."""

    english_recipes = load_jsonl(ENGLISH_FILE)
    metadata_recipes = load_jsonl(METADATA_FILE)

    metadata_by_id = {
        recipe["id"]: recipe
        for recipe in metadata_recipes
        if recipe.get("id")
    }

    matched_recipes = []

    for recipe in english_recipes:

        recipe_id = recipe.get("id")
        metadata = metadata_by_id.get(recipe_id)

        if metadata is not None:
            matched_recipes.append((recipe, metadata))

    print(f"English recipes: {len(english_recipes)}")
    print(f"Metadata records: {len(metadata_recipes)}")
    print(f"Matched recipes: {len(matched_recipes)}")

    return matched_recipes


def convert_recipes(matched_recipes):
    """Convert matched recipes into the project recipe format."""

    converted_recipes = []

    for recipe, metadata in matched_recipes:

        name = recipe.get("name", "")
        steps = recipe.get("steps", [])

        if not isinstance(name, str) or not name.strip():
            continue

        if not isinstance(steps, list):
            continue

        # Prepare instructions
        instructions = " ".join(
            step.strip()
            for step in steps
            if isinstance(step, str) and step.strip()
        )

        if not instructions:
            continue

        # Prepare ingredients
        text_ingredients = recipe.get("ingredients", [])
        metadata_ingredients = metadata.get("ingredients", [])

        if not isinstance(text_ingredients, list):
            continue

        if not isinstance(metadata_ingredients, list):
            metadata_ingredients = []

        ingredients = []

        for index, ingredient in enumerate(text_ingredients):

            if not isinstance(ingredient, dict):
                continue

            ingredient_name = ingredient.get("name", "")

            if not isinstance(ingredient_name, str):
                continue

            ingredient_name = ingredient_name.strip()

            if not ingredient_name:
                continue

            amount_text = ""

            if index < len(metadata_ingredients):

                amount_data = metadata_ingredients[index]

                if isinstance(amount_data, dict):

                    quantity = amount_data.get("qty")
                    unit = amount_data.get("unit")

                    if quantity is not None:
                        amount_text = str(quantity)

                    if unit:
                        amount_text = f"{amount_text} {unit}".strip()

            if amount_text:
                ingredients.append(
                    f"{amount_text} {ingredient_name}"
                )
            else:
                ingredients.append(ingredient_name)

        if not ingredients:
            continue

        # Calculate total cooking time
        time_data = metadata.get("time_min", {})

        if not isinstance(time_data, dict):
            continue

        prep_time = time_data.get("prep") or 0
        cook_time = time_data.get("cook") or 0

        if (
            not isinstance(prep_time, (int, float))
            or not isinstance(cook_time, (int, float))
            or prep_time < 0
            or cook_time < 0
        ):
            continue

        cooking_time = prep_time + cook_time

        if cooking_time <= 0:
            continue

        # Validate servings
        servings = metadata.get("servings")

        if (
            not isinstance(servings, int)
            or isinstance(servings, bool)
            or servings <= 0
        ):
            continue

        # Get category
        category = metadata.get("category") or "Uncategorized"

        if not isinstance(category, str):
            category = "Uncategorized"

        # Preserve source and license information
        provenance = metadata.get("provenance", {})

        if not isinstance(provenance, dict):
            provenance = {}

        converted_recipe = {
            "name": name.strip(),
            "ingredients": ingredients,
            "instructions": instructions,
            "cooking_time": cooking_time,
            "category": category.strip(),
            "servings": servings,
            "source_id": recipe.get("id"),
            "source_url": provenance.get("url"),
            "source_license": provenance.get("license"),
            "attribution": provenance.get("attribution")
        }

        converted_recipes.append(converted_recipe)

    skipped = len(matched_recipes) - len(converted_recipes)

    print(f"Successfully converted recipes: {len(converted_recipes)}")
    print(f"Skipped recipes: {skipped}")

    return converted_recipes


def save_recipes(recipes):
    """Save converted recipes to a JSON file."""

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            recipes,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"\nConverted dataset saved to: {OUTPUT_FILE.name}")


def main():
    """Run the complete dataset conversion process."""

    matched_recipes = match_recipes()

    converted_recipes = convert_recipes(matched_recipes)

    save_recipes(converted_recipes)


if __name__ == "__main__":
    main()
