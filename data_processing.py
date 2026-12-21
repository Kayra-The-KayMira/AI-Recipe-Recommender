
import json
import re
from pathlib import Path

from data_loader import load_recipes as load_source_recipes


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "recipes_cleaned.json"
REVIEW_FILE = BASE_DIR / "titles_to_review.json"


# Only safe, explicitly known spelling corrections.
SPELLING_CORRECTIONS = {
    "finaly": "finely",
    "recieve": "receive",
    "ingedients": "ingredients",
    "teh": "the",
}


# Common Polish words and recipe terms.
POLISH_WORDS = {
    "z", "ze", "na", "do", "w", "i", "oraz",
    "kurczak", "kurczaka", "wolowina", "wieprzowina",
    "ziemniaki", "ziemniakow", "jablka", "jablko",
    "ser", "mieso", "ryz", "zupa", "ciasto",
    "salatka", "sos", "cebula", "czosnek",
    "marchew", "kapusta", "grzyby", "smazony",
    "gotowany", "pieczony", "wedzony", "kluski",
    "kaczka", "winogronami", "barszcz", "czerwony",
    "mleko", "slodki", "slodka", "pikantna",
    "kakao", "korzenne", "ciapkapusta",
    "ajnlauf", "wodzionka", "hekele",
    "kartoffelsalat", "krowki", "omlet",
    "faworki", "mazurek", "makowy", "pianka",
    "malinowa", "legumina", "czekoladowa",
    "zapiekanka", "keks", "biale", "slaskie",
    "ziemniaczane", "sernik", "truskawkowy",
}


# Recognized English words used in recipe titles.
ENGLISH_WORDS = {
    "and", "with", "the", "of", "in", "for",
    "a", "an", "to", "from",
    "chicken", "beef", "pork", "rice", "soup",
    "salad", "potato", "potatoes", "sauce",
    "bread", "garlic", "cheese", "egg", "eggs",
    "spicy", "sweet", "roasted", "fried", "baked",
    "steamed", "cooked", "grilled", "curry",
    "vegetable", "vegetables", "coconut", "milk",
    "chocolate", "fruit", "noodle", "noodles",
    "dumplings", "herring", "mashed", "braised",
    "dessert", "cake", "pasta", "tomato",
    "clear", "polish", "beetroot", "dark",
    "grapes", "red", "wine", "stuffed",
    "melon", "orange", "liqueur", "hot",
    "cornflake", "skewers", "current", "grape",
    "fudge", "german", "middle", "eastern",
    "spiced", "drop", "silesian", "sauerkraut",
    "cocoa", "burritos", "bean", "beans",
    "classic", "french", "omelette", "omelet",
    "pizza", "dough", "spaghetti", "diavola",
    "moussaka", "snails", "escargots",
    "cannelloni", "carbonara", "lasagne",
    "shrimp", "leek", "norwegian", "marinated",
    "salmon", "waffles", "crispy", "homemade",
    "caramel", "fish", "valentine", "sorbet",
    "cocktail", "no", "bake", "slice",
    "broth", "meat", "patties", "pancakes",
    "burgundy", "florentine", "traditional",
    "jewish", "sabbath", "stew", "eggplant",
    "eggnog", "kyiv", "white", "colourful",
    "layered", "bell", "pepper", "mozzarella",
    "meatloaf", "croutons", "zebra", "strawberry",
    "cheesecake", "bulgarian", "cold", "cucumber",
    "greek", "party", "green", "herb", "ravioli",
    "spinach", "gratin", "quark", "tart",
    "mousse", "czech", "pickled", "sausages",
    "hungarian", "flatbreads", "poached", "barolo",
    "savory", "savoury", "fruitcake", "angel",
    "wings", "neapolitan", "pudding", "poppy",
    "seed", "walnut", "brittle", "raspberry",
    "yogurt", "borderlands", "linden", "flower",
    "hiroshima", "style", "japanese", "savoury",
    "pancake", "quiche", "lorraine", "gazpacho",
    "souvlaki", "okonomiyaki", "raffaello",
    "silesian", "potato", "gratin", "angel",
}


def get_words(text):
    """Extract normalized words from text."""

    return set(re.findall(r"[a-zA-Z]+", text.lower()))


def contains_polish_characters(text):
    """Detect Polish-specific characters."""

    polish_characters = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"
    return any(char in polish_characters for char in text)


def looks_polish(text):
    """Detect likely Polish words or characters."""

    if contains_polish_characters(text):
        return True

    words = get_words(text)

    return bool(words.intersection(POLISH_WORDS))


def english_score(text):
    """Count recognized English words."""

    words = get_words(text)

    return len(words.intersection(ENGLISH_WORDS))


def normalize_title(title):
    """Normalize spaces and title capitalization."""

    title = " ".join(title.split())

    if not title:
        return ""

    words = title.title().split()

    lowercase_words = {
        "And", "With", "The", "Of", "In",
        "For", "A", "An", "To", "From"
    }

    for index in range(1, len(words)):
        if words[index] in lowercase_words:
            words[index] = words[index].lower()

    return " ".join(words)


def clean_recipe_name(name):
    """
    Select the most likely English title.

    Polish (English) -> English
    English (Polish) -> English
    English only -> normalized English

    Uncertain titles remain marked for review.
    """

    if not isinstance(name, str):
        return "", True

    original_name = " ".join(name.split())

    if not original_name:
        return "", True

    # Find the title before parentheses and all parenthetical descriptions.
    outside_title = re.split(r"\s*\(", original_name, maxsplit=1)[0].strip()

    parenthetical_titles = re.findall(
        r"\(([^()]*)\)",
        original_name
    )

    # No parentheses: keep the original title.
    if not parenthetical_titles:
        return normalize_title(original_name), looks_polish(original_name)

    candidates = [outside_title] + [
        title.strip() for title in parenthetical_titles if title.strip()
    ]

    # Remove empty and duplicate candidates.
    candidates = list(dict.fromkeys(
        candidate for candidate in candidates if candidate
    ))

    # Prefer a candidate that looks English and has at least
    # two recognized English words.
    english_candidates = [
        candidate
        for candidate in candidates
        if not looks_polish(candidate)
        and english_score(candidate) >= 2
    ]

    if english_candidates:
        # Choose the candidate with the highest English word score.
        selected_name = max(
            english_candidates,
            key=english_score
        )

        return normalize_title(selected_name), False

    # If no clear English candidate exists, preserve the outside title.
    return normalize_title(outside_title), True


def clean_instructions(instructions):
    """Clean instruction formatting and known spelling mistakes."""

    if isinstance(instructions, list):
        instructions = " ".join(
            step.strip()
            for step in instructions
            if isinstance(step, str) and step.strip()
        )

    if not isinstance(instructions, str):
        return ""

    instructions = " ".join(instructions.split())

    for wrong, correct in SPELLING_CORRECTIONS.items():
        pattern = re.compile(
            rf"\b{re.escape(wrong)}\b",
            re.IGNORECASE
        )

        instructions = pattern.sub(correct, instructions)

    return instructions.strip()


def clean_recipes(recipes):
    """Clean and standardize recipe information."""

    cleaned_recipes = []
    seen_ids = set()

    for recipe in recipes:

        if not isinstance(recipe, dict):
            continue

        recipe_id = recipe.get("id")

        # Do not change recipe IDs.
        if recipe_id is not None and recipe_id in seen_ids:
            continue

        original_name = recipe.get("name", "")
        name, needs_review = clean_recipe_name(original_name)

        ingredients = recipe.get("ingredients", [])

        if not isinstance(ingredients, list):
            ingredients = []

        cleaned_ingredients = []

        for ingredient in ingredients:

            if isinstance(ingredient, dict):
                ingredient = ingredient.get("name", "")

            if isinstance(ingredient, str) and ingredient.strip():

                cleaned_ingredient = ingredient.strip().lower()

                if cleaned_ingredient not in cleaned_ingredients:
                    cleaned_ingredients.append(cleaned_ingredient)

        instructions = clean_instructions(
            recipe.get("instructions", [])
        )

        summary = recipe.get("summary", "")

        if not isinstance(summary, str):
            summary = ""

        cooking_time = recipe.get("cooking_time")

        if (
            not isinstance(cooking_time, (int, float))
            or isinstance(cooking_time, bool)
            or cooking_time <= 0
        ):
            cooking_time = None

        servings = recipe.get("servings")

        if (
            not isinstance(servings, int)
            or isinstance(servings, bool)
            or servings <= 0
        ):
            servings = None

        category = recipe.get("category")

        if not isinstance(category, str) or not category.strip():
            category = "Uncategorized"

        # Keep recipes with missing cooking time or servings.
        if not name or not cleaned_ingredients or not instructions:
            continue

        cleaned_recipe = {
            "id": recipe_id,
            "name": name,
            "original_name": original_name,
            "title_needs_review": needs_review,
            "ingredients": cleaned_ingredients,
            "summary": summary,
            "instructions": instructions,
            "cooking_time": cooking_time,
            "category": category.strip(),
            "servings": servings
        }

        for field in ("cuisine", "allergens", "tags"):
            if field in recipe:
                cleaned_recipe[field] = recipe[field]

        cleaned_recipes.append(cleaned_recipe)

        if recipe_id is not None:
            seen_ids.add(recipe_id)

    return cleaned_recipes


def process_recipes():
    """Load source recipes and clean them."""

    recipes = load_source_recipes()
    cleaned_recipes = clean_recipes(recipes)

    review_recipes = [
        {
            "id": recipe["id"],
            "original_name": recipe["original_name"],
            "current_name": recipe["name"]
        }
        for recipe in cleaned_recipes
        if recipe["title_needs_review"]
    ]

    with open(REVIEW_FILE, "w", encoding="utf-8") as file:
        json.dump(
            review_recipes,
            file,
            ensure_ascii=False,
            indent=4
        )

    missing_time = sum(
        1 for recipe in cleaned_recipes
        if recipe["cooking_time"] is None
    )

    print("\nRECIPE DATA PROCESSING REPORT")
    print("-----------------------------")
    print(f"Loaded recipes: {len(recipes)}")
    print(f"Cleaned recipes: {len(cleaned_recipes)}")
    print(f"Removed recipes: {len(recipes) - len(cleaned_recipes)}")
    print(f"Titles needing review: {len(review_recipes)}")
    print(f"Recipes without cooking time: {missing_time}")
    print(f"\nReview file: {REVIEW_FILE}")

    return cleaned_recipes


def save_recipes(recipes):
    """Save cleaned recipes without changing source files."""

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            recipes,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"\nSaved file: {OUTPUT_FILE}")


def prepare_embedding_text(recipe):
    """Prepare cleaned recipe information for embeddings."""

    ingredients = recipe.get("ingredients", [])

    return (
        f"Recipe: {recipe.get('name', '')}. "
        f"Ingredients: {', '.join(ingredients)}. "
        f"Summary: {recipe.get('summary', '')}. "
        f"Instructions: {recipe.get('instructions', '')}. "
        f"Category: {recipe.get('category', '')}."
    )


if __name__ == "__main__":

    processed_recipes = process_recipes()

    save_recipes(processed_recipes)

    print("\nTITLE SELECTION TESTS")
    print("---------------------")

    test_names = [
        "Burritos (chicken and red bean burritos)",
        "Omlet (classic French omelette)",
        "Raffaello (no-bake coconut slice)",
        "Pizza dough (Pizza - ciasto)",
        "Kaczka z winogronami (duck braised with red wine and dark grapes)",
        "Kluski biołe (kluski śląskie) (white Silesian dumplings)",
        "Keks (Polish fruitcake)",
        "Legumina czekoladowa (chilled chocolate pudding)",
        "Gazpacho",
        "Quiche Lorraine"
    ]

    for test_name in test_names:
        cleaned_name, review = clean_recipe_name(test_name)

        print(
            f"{test_name} -> {cleaned_name} "
            f"| Review: {review}"
        )

    print("\nFIRST 10 CLEANED RECIPES")
    print("------------------------")

    for recipe in processed_recipes[:10]:
        print(f"\nID: {recipe['id']}")
        print(f"Name: {recipe['name']}")
        print(f"Original name: {recipe['original_name']}")
        print(f"Needs review: {recipe['title_needs_review']}")
