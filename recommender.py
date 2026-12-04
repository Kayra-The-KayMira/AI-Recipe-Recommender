
from embedding_recommender import (
    calculate_recipe_similarity,
    ingredients_match
)

RECIPES = [
    {
        "name": "Cheese Omlette",
        "ingredients": ["egg", "cheese"],
        "instruction": "Beat the eggs, add cheese, and cook in a pan.",
        "cooking_time": 10
    },
    {
        "name": "Tomato Pasta",
        "ingredients": ["tomato", "pasta"],
        "instruction": "Cook the pasta. Prepare a tomato sauce and mix them.",
        "cooking_time": 20
    },
    {
        "name": "Vegetable Omelette",
        "ingredients": ["egg", "tomato", "pepper"],
        "instruction": "Chop the vegetables, beat the eggs, and cook everything in a pan",
        "cooking_time": 10
    },
    {
        "name": "Cheese Sandwich",
        "ingredients": ["bread", "cheese", "tomato"],
        "instructions": "Place cheese and sliced tomato between bread slices",
        "cooking_time": 5
    }
]


def recommend_recipes(
    user_ingredients,
    max_cooking_time=None,
    recipes=None,
    use_ai=True
):

    if not isinstance(user_ingredients, (list, tuple, set)):
        return []

    if max_cooking_time is not None:
        if isinstance(max_cooking_time, bool):
            return []

        if not isinstance(max_cooking_time, (int, float)):
            return []

        if max_cooking_time < 0:
            return []

    user_ingredients = {
        ingredient.strip().lower()
        for ingredient in user_ingredients
        if isinstance(ingredient, str) and ingredient.strip()
    }

    if not user_ingredients:
        return []

    if recipes is None:
        recipes = RECIPES

    if not isinstance(recipes, (list, tuple)):
        return []

    if not recipes:
        return []

    recommendations = []

    for recipe in recipes:

        recipe_time = recipe.get("cooking_time")

        if max_cooking_time is not None:
            if (
                recipe_time is None
                or isinstance(recipe_time, bool)
                or not isinstance(recipe_time, (int, float))
                or recipe_time > max_cooking_time
            ):
                continue

        recipe_ingredients = {
            ingredient.strip().lower()
            for ingredient in recipe.get("ingredients", [])
            if isinstance(ingredient, str) and ingredient.strip()
        }

        if not recipe_ingredients:
            continue

        matching_ingredients = set()

        # Find matching recipe ingredients
        for recipe_ingredient in recipe_ingredients:
            for user_ingredient in user_ingredients:
                if ingredients_match(user_ingredient, recipe_ingredient):
                    matching_ingredients.add(recipe_ingredient)
                    break

        # Only recipes with at least one matching ingredient
        # are included in the recommendation list.
        if not matching_ingredients:
            continue

        missing_ingredients = recipe_ingredients - matching_ingredients

        # Percentage of recipe ingredients available to user
        match_percentage = (
            len(matching_ingredients) / len(recipe_ingredients)
        ) * 100

        # Percentage of user ingredients found in recipe
        ingredient_coverage = (
            len([
                ingredient
                for ingredient in user_ingredients
                if any(
                    ingredients_match(ingredient, recipe_ingredient)
                    for recipe_ingredient in recipe_ingredients
                )
            ]) / len(user_ingredients)
        )

        recommendations.append({
            **recipe,
            "matching_ingredients": sorted(matching_ingredients),
            "missing_ingredients": sorted(missing_ingredients),
            "match_count": len(matching_ingredients),
            "match_percentage": round(match_percentage, 2),
            "ingredient_coverage": round(ingredient_coverage, 4),
            "is_complete": len(missing_ingredients) == 0
        })

    # Calculate cooking time scores using eligible recipes
    cooking_times = [
        recipe.get("cooking_time")
        for recipe in recommendations
        if isinstance(recipe.get("cooking_time"), (int, float))
        and not isinstance(recipe.get("cooking_time"), bool)
    ]

    min_time = min(cooking_times) if cooking_times else None
    max_time = max(cooking_times) if cooking_times else None

    for recipe in recommendations:

        recipe_time = recipe.get("cooking_time")

        if recipe_time is None or min_time is None:
            time_score = 0

        elif max_time == min_time:
            time_score = 100

        else:
            time_score = (
                (max_time - recipe_time) / (max_time - min_time)
            ) * 100

        semantic_similarity = 0

        if use_ai:
            semantic_similarity = max(
                0,
                calculate_recipe_similarity(user_ingredients, recipe)
            )

        # Coverage-aware relevance score
        relevance_score = (
            recipe["ingredient_coverage"] * 0.75
            + semantic_similarity * 0.25
        )

        # Keep cooking time as a separate score component
        recommendation_score = (
            relevance_score * 100 * 0.8
            + time_score * 0.2
        )

        recipe["semantic_similarity"] = round(
            semantic_similarity, 4
        )

        recipe["relevance_score"] = round(
            relevance_score * 100, 2
        )

        recipe["time_score"] = round(time_score, 2)

        recipe["ai_score"] = round(
            semantic_similarity * 100, 2
        )

        recipe["recommendation_score"] = round(
            recommendation_score, 2
        )

    recommendations.sort(
        key=lambda recipe: (
            -recipe["recommendation_score"],
            -recipe["ingredient_coverage"],
            -recipe["match_percentage"],
            recipe.get("cooking_time")
            if recipe.get("cooking_time") is not None
            else float("inf")
        )
    )

    return recommendations
