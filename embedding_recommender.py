
from sentence_transformers import SentenceTransformer, util

# Store previously calculated embeddings
EMBEDDING_CACHE = {}

RECIPE_EMBEDDING_CACHE = {}

# Load the embedding model
model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)


# Known ingredient synonyms

INGREDIENT_ALIASES = {
    # Vegetable synonyms
    "aubergine": "eggplant",
    "courgette": "zucchini",
    "coriander": "cilantro",
    "garbanzo beans": "chickpeas",
    "chickpea": "chickpeas",
    "spring onion": "green onion",
    "scallion": "green onion",

    # Chili variations
    "chilli": "chili",
    "chilli pepper": "chili pepper",

    # Egg variations
    "eggs": "egg",
    "egg yolks": "egg yolk",
    "egg whites": "egg white",

    # Other common variations
    "ground beef": "minced beef",
    "powdered sugar": "icing sugar"
}

def singularize_ingredient(ingredient):
    """Convert common English plural ingredient names to singular."""

    words = ingredient.split()

    if not words:
        return ingredient

    word = words[-1]

    # Common irregular plurals
    irregular_plurals = {
        "leaves": "leaf",
        "loaves": "loaf",
        "mice": "mouse",
        "teeth": "tooth",
        "feet": "foot",
        "men": "man",
        "women": "woman",
        "children": "child"
    }

    if word in irregular_plurals:
        words[-1] = irregular_plurals[word]

    # Berries -> berry, cherries -> cherry
    elif len(word) > 4 and word.endswith("ies"):
        words[-1] = word[:-3] + "y"

    # Tomatoes -> tomato, potatoes -> potato
    elif len(word) > 4 and word.endswith("oes"):
        words[-1] = word[:-2]

    # Dishes -> dish, boxes -> box, matches -> match
    elif len(word) > 4 and word.endswith(("ches", "shes", "xes", "zes")):
        words[-1] = word[:-2]

    # Onions -> onion, carrots -> carrot
    elif (
        len(word) > 3
        and word.endswith("s")
        and not word.endswith(("ss", "us", "is"))
    ):
        words[-1] = word[:-1]

    return " ".join(words)

def normalize_ingredient(ingredient):
    ingredient = ingredient.strip().lower()
    ingredient = " ".join(ingredient.split())

    # Apply known aliases first
    ingredient = INGREDIENT_ALIASES.get(
        ingredient,
        ingredient
    )

    # Convert common plural forms to singular
    ingredient = singularize_ingredient(ingredient)

    # Apply aliases once more after singularization
    return INGREDIENT_ALIASES.get(
        ingredient,
        ingredient
    )


def ingredient_match_score(user_ingredient, recipe_ingredient):
    """
    Return ingredient matching score:
    1.0 = exact match
    0.5 = partial match
    0.0 = no match
    """

    user_ingredient = normalize_ingredient(user_ingredient)
    recipe_ingredient = normalize_ingredient(recipe_ingredient)

    # Exact match
    if user_ingredient == recipe_ingredient:
        return 1.0

    # General and specific egg parts partially match
    egg_parts = ("egg yolk", "egg white")

    if user_ingredient == "egg" and recipe_ingredient in egg_parts:
        return 0.5

    if recipe_ingredient == "egg" and user_ingredient in egg_parts:
        return 0.5

    # General cheese matches specific cheese varieties partially
    if user_ingredient == "cheese":
        if "cheese" in recipe_ingredient:
            return 0.5

    # Specific cheese can partially match general cheese
    if recipe_ingredient == "cheese":
        if "cheese" in user_ingredient:
            return 0.5

    return 0.0


def ingredients_match(user_ingredient, recipe_ingredient):
    """
    Backward-compatible boolean matching function.
    """

    return ingredient_match_score(
        user_ingredient,
        recipe_ingredient
    ) > 0


def get_embedding(ingredient):

    ingredient = normalize_ingredient(ingredient)

    if ingredient not in EMBEDDING_CACHE:
        EMBEDDING_CACHE[ingredient] = model.encode(
            ingredient,
            convert_to_tensor=True
        )

    return EMBEDDING_CACHE[ingredient]


def get_recipe_embedding(recipe):

    ingredients = recipe.get("ingredients", [])

    if not isinstance(ingredients, (list, tuple, set)):
        return None

    normalized_ingredients = tuple(sorted({
        normalize_ingredient(ingredient)
        for ingredient in ingredients
        if isinstance(ingredient, str) and ingredient.strip()
    }))

    if not normalized_ingredients:
        return None

    if normalized_ingredients not in RECIPE_EMBEDDING_CACHE:

        recipe_text = "Ingredients: " + ", ".join(
            normalized_ingredients
        )

        RECIPE_EMBEDDING_CACHE[normalized_ingredients] = model.encode(
            recipe_text,
            convert_to_tensor=True
        )

    return RECIPE_EMBEDDING_CACHE[normalized_ingredients]


def calculate_recipe_similarity(user_ingredients, recipe):

    if not isinstance(user_ingredients, (list, tuple, set)):
        return 0.0

    normalized_user_ingredients = sorted({
        normalize_ingredient(ingredient)
        for ingredient in user_ingredients
        if isinstance(ingredient, str) and ingredient.strip()
    })

    if not normalized_user_ingredients:
        return 0.0

    recipe_embedding = get_recipe_embedding(recipe)

    if recipe_embedding is None:
        return 0.0

    user_text = "Ingredients: " + ", ".join(
        normalized_user_ingredients
    )

    user_embedding = model.encode(
        user_text,
        convert_to_tensor=True
    )

    similarity = util.cos_sim(
        user_embedding,
        recipe_embedding
    )

    return float(similarity.item())


def calculate_similarity(ingredient1, ingredient2):

    ingredient1 = normalize_ingredient(ingredient1)
    ingredient2 = normalize_ingredient(ingredient2)

    if ingredient1 == ingredient2:
        return 1.0

    embedding1 = get_embedding(ingredient1)
    embedding2 = get_embedding(ingredient2)

    similarity = util.cos_sim(
        embedding1,
        embedding2
    )

    return float(similarity.item())


if __name__ == "__main__":

    test_recipes = [
        {
            "name": "Cheese Omelette",
            "ingredients": ["egg", "cheese"]
        },
        {
            "name": "Tomato Pasta",
            "ingredients": ["tomato", "pasta"]
        },
        {
            "name": "Chocolate Cake",
            "ingredients": ["chocolate", "flour", "sugar"]
        }
    ]

    test_scenarios = [
        ["egg", "cheese"],
        ["tomato", "pasta"]
    ]

    for user_ingredients in test_scenarios:

        print("\nUser Ingredients:", user_ingredients)
        print("-" * 40)

        results = []

        for recipe in test_recipes:

            score = calculate_recipe_similarity(
                user_ingredients,
                recipe
            )

            results.append({
                "name": recipe["name"],
                "ai_similarity": score
            })

        results.sort(
            key=lambda item: item["ai_similarity"],
            reverse=True
        )

        for result in results:
            print(
                f"{result['name']}: "
                f"{result['ai_similarity']:.4f}"
            )

    print("\nCached Recipes:", len(RECIPE_EMBEDDING_CACHE))

    print("\n" + "=" * 50)
    print("RAW EMBEDDING SIMILARITY TEST")
    print("=" * 50)

    similarity_tests = [
        ("chickpeas", "garbanzo beans"),
        ("red onion", "onion"),
        ("lime", "lemon"),
        ("spinach", "lettuce"),
        ("potato", "chocolate")
    ]

    for ingredient1, ingredient2 in similarity_tests:
        score = calculate_similarity(
            ingredient1,
            ingredient2
        )

        print(
            f"{ingredient1} vs {ingredient2}: "
            f"{score:.4f}"
        )


