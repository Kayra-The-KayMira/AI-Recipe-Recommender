
import unittest
from unittest.mock import patch

from recommender import recommend_recipes
from embedding_recommender import calculate_recipe_similarity

class TestRecommendRecipes(unittest.TestCase):

    def setUp(self):
        self.recipes = [
            {
                "name": "Test Omelette",
                "ingredients": ["egg", "cheese"],
                "cooking_time": 10
            },
            {
                "name": "Test Pasta",
                "ingredients": ["egg", "cheese", "tomato", "pasta"],
                "cooking_time": 20
            }
        ]

    def test_empty_ingredients(self):
        result = recommend_recipes([], recipes=self.recipes)
        self.assertEqual(result, [])

    def test_invalid_input(self):
        result = recommend_recipes(123, recipes=self.recipes)
        self.assertEqual(result, [])

    def test_perfect_match(self):
        result = recommend_recipes(
            ["egg", "cheese"],
            recipes=self.recipes
        )

        self.assertEqual(result[0]["match_percentage"], 100.0)
        self.assertTrue(result[0]["is_complete"])

    def test_missing_ingredients(self):
        result = recommend_recipes(
            ["egg", "cheese"],
            recipes=self.recipes
        )

        pasta = next(
            recipe for recipe in result
            if recipe["name"] == "Test Pasta"
        )

        self.assertEqual(
            pasta["missing_ingredients"],
            ["pasta", "tomato"]
        )

    def test_recommendation_score(self):
        result = recommend_recipes(
            ["egg"],
            recipes=self.recipes,
            use_ai=False
        )

        omelette = next(
            recipe for recipe in result
            if recipe["name"] == "Test Omelette"
        )

        pasta = next(
            recipe for recipe in result
            if recipe["name"] == "Test Pasta"
        )

        self.assertEqual(
            omelette["recommendation_score"],
            80.0
        )

        self.assertEqual(
            pasta["recommendation_score"],
            60.0
        )

    def test_ingredient_coverage(self):
        result = recommend_recipes(
            ["egg", "cheese"],
            recipes=self.recipes,
            use_ai=False
        )

        omelette = next(
            recipe for recipe in result
            if recipe["name"] == "Test Omelette"
        )

        pasta = next(
            recipe for recipe in result
            if recipe["name"] == "Test Pasta"
        )

        self.assertEqual(omelette["ingredient_coverage"], 1.0)
        self.assertEqual(pasta["ingredient_coverage"], 1.0)
        self.assertEqual(pasta["match_percentage"], 50.0)

    @patch("recommender.calculate_recipe_similarity", return_value=0.8)
    def test_relevance_score(self, mock_similarity):
        result = recommend_recipes(
            ["egg"],
            recipes=self.recipes,
            use_ai=True
        )

        omelette = next(
            recipe for recipe in result
            if recipe["name"] == "Test Omelette"
        )

        # 0.75 * 1.0 + 0.25 * 0.8 = 0.95
        self.assertEqual(omelette["relevance_score"], 95.0)
        self.assertEqual(omelette["semantic_similarity"], 0.8)

        mock_similarity.assert_called()

    def test_cooking_time_filter(self):
        result = recommend_recipes(
            ["egg", "cheese"],
            max_cooking_time=10,
            recipes=self.recipes
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Test Omelette")

    def test_empty_recipe_list(self):
        result = recommend_recipes(
            ["egg"],
            recipes=[]
        )

        self.assertEqual(result, [])

    def test_ai_enabled(self):
        result = recommend_recipes(
            ["egg", "cheese"],
            recipes=self.recipes,
            use_ai=True
        )

        self.assertTrue(len(result) > 0)

        for recipe in result:
            self.assertIn("ai_score", recipe)
            self.assertIn("recommendation_score", recipe)

    def test_ai_changes_recommendation_score(self):
        classic_result = recommend_recipes(
            ["egg"],
            recipes = self.recipes,
            use_ai = False
        )

        ai_result = recommend_recipes(
            ["egg"],
            recipes = self.recipes,
            use_ai = True
        )

        classic_omelette = next(
            recipe for recipe in classic_result
            if recipe["name"] == "Test Omelette"
        )

        ai_omelette = next(
            recipe for recipe in ai_result
            if recipe["name"] == "Test Omelette"
        )

        self.assertNotEqual(
            classic_omelette["recommendation_score"],
            ai_omelette["recommendation_score"]
        )

    def test_ai_disabled(self):
        result = recommend_recipes(
            ["egg", "cheese"],
            recipes=self.recipes,
            use_ai=False
        )

        self.assertTrue(len(result) > 0)

        for recipe in result:
            self.assertEqual(recipe["ai_score"], 0)

    def test_general_cheese_matches_cheese_varieties(self):
        recipes = [
            {
                "name": "Feta Salad",
                "ingredients": ["feta cheese", "tomato"],
                "cooking_time": 10
            },
            {
                "name": "Cheddar Sandwich",
                "ingredients": ["cheddar cheese", "bread"],
                "cooking_time": 10
            },
            {
                "name": "Chocolate Cake",
                "ingredients": ["chocolate", "flour"],
                "cooking_time": 10
            }
        ]

        results = recommend_recipes(
            ["cheese"],
            recipes = recipes,
            use_ai = False
        )

        recipe_names = [recipe["name"] for recipe in results]

        self.assertIn("Feta Salad", recipe_names)
        self.assertIn("Cheddar Sandwich", recipe_names)
        self.assertNotIn("Chocolate Cake", recipe_names)

    def test_specific_cheese_does_not_match_other_cheese(self):
        recipes = [
            {
                "name": "Cheddar Sandwich",
                "ingredients": ["cheddar cheese", "bread"],
                "cooking_time": 10
            }
    ]

        results = recommend_recipes(
            ["feta cheese"],
            recipes=recipes,
            use_ai=False
        )

        self.assertEqual(len(results), 0)

    def test_egg_matches_eggs_yolks_and_whites(self):
        recipes = [
            {
                "name": "Egg Recipe",
                "ingredients": ["eggs", "salt"],
                "cooking_time": 10
            },
            {
                "name": "Egg Yolk Recipe",
                "ingredients": ["egg yolks", "salt"],
                "cooking_time": 10
            },
            {
                "name": "Egg White Recipe",
                "ingredients": ["egg whites", "salt"],
                "cooking_time": 10
            }
        ]

        results = recommend_recipes(
            ["egg"],
            recipes=recipes,
            use_ai=False
        )

        recipe_names = [recipe["name"] for recipe in results]

        self.assertIn("Egg Recipe", recipe_names)
        self.assertIn("Egg Yolk Recipe", recipe_names)
        self.assertIn("Egg White Recipe", recipe_names)

    def test_egg_yolk_does_not_match_egg_white(self):
        recipes = [
            {
                "name": "Egg White Recipe",
                "ingredients": ["egg whites", "salt"],
                "cooking_time": 10
            }
        ]

        results = recommend_recipes(
            ["egg yolk"],
            recipes=recipes,
            use_ai=False
        )

        self.assertEqual(len(results), 0)

    def test_ingredient_aliases(self):
        from embedding_recommender import normalize_ingredient

        self.assertEqual(normalize_ingredient("aubergine"), "eggplant")
        self.assertEqual(normalize_ingredient("courgette"), "zucchini")
        self.assertEqual(normalize_ingredient("garbanzo beans"), "chickpeas")
        self.assertEqual(normalize_ingredient("chickpea"), "chickpeas")
        self.assertEqual(normalize_ingredient("spring onion"), "green onion")
        self.assertEqual(normalize_ingredient("scallion"), "green onion")
        self.assertEqual(normalize_ingredient("chilli"), "chili")
        self.assertEqual(normalize_ingredient("eggs"), "egg")

    def test_ingredient_whitespace_normalization(self):
        from embedding_recommender import normalize_ingredient

        self.assertEqual(
            normalize_ingredient("  red   onion "),
            "red onion"
        )

    def test_plural_ingredient_normalization(self):
        from embedding_recommender import normalize_ingredient

        self.assertEqual(normalize_ingredient("carrots"), "carrot")
        self.assertEqual(normalize_ingredient("potatoes"), "potato")
        self.assertEqual(normalize_ingredient("tomatoes"), "tomato")
        self.assertEqual(normalize_ingredient("onions"), "onion")
        self.assertEqual(normalize_ingredient("mushrooms"), "mushroom")


    def test_plural_ingredient_matching(self):
        from embedding_recommender import ingredients_match

        self.assertTrue(ingredients_match("carrot", "carrots"))
        self.assertTrue(ingredients_match("potatoes", "potato"))
        self.assertTrue(ingredients_match("tomato", "tomatoes"))

    def test_plural_normalization_preserves_non_plural_words(self):
        from embedding_recommender import normalize_ingredient

        self.assertEqual(normalize_ingredient("asparagus"), "asparagus")
        self.assertEqual(normalize_ingredient("couscous"), "couscous")
        self.assertEqual(normalize_ingredient("glass"), "glass")

    def test_plural_multiword_ingredient(self):
        from embedding_recommender import normalize_ingredient

        self.assertEqual(
            normalize_ingredient("green onions"),
            "green onion"
        )

    def test_irregular_plural_normalization(self):
        from embedding_recommender import normalize_ingredient

        self.assertEqual(normalize_ingredient("leaves"), "leaf")
        self.assertEqual(normalize_ingredient("loaves"), "loaf")
        self.assertEqual(normalize_ingredient("mice"), "mouse")
        self.assertEqual(normalize_ingredient("teeth"), "tooth")

    def test_normalization_does_not_match_unrelated_ingredients(self):
        from embedding_recommender import ingredients_match

        self.assertFalse(ingredients_match("carrot", "chocolate"))
        self.assertFalse(ingredients_match("potato", "tomato"))
        self.assertFalse(ingredients_match("egg yolk", "egg white"))
        self.assertFalse(ingredients_match("feta cheese", "cheddar cheese"))
        self.assertFalse(ingredients_match("lime", "lemon"))

    def test_partial_ingredient_matching(self):
        recipes = [
            {
                "id": 1,
                "name": "Egg Yolk Recipe",
                "ingredients": ["egg yolk"],
                "cooking_time": 10
            },
            {
                "id": 2,
                "name": "Egg Recipe",
                "ingredients": ["egg"],
                "cooking_time": 10
            }
        ]

        results = recommend_recipes(
            ["egg"],
            recipes=recipes,
            use_ai=False
        )

        egg_yolk_recipe = next(
            recipe for recipe in results
            if recipe["name"] == "Egg Yolk Recipe"
        )

        egg_recipe = next(
            recipe for recipe in results
            if recipe["name"] == "Egg Recipe"
        )

        self.assertEqual(
            egg_yolk_recipe["match_percentage"],
            50.0
        )

        self.assertEqual(
            egg_recipe["match_percentage"],
            100.0
        )

        self.assertEqual(
            egg_yolk_recipe["partial_matching_ingredients"],
            ["egg yolk"]
        )

        self.assertEqual(
            egg_recipe["exact_matching_ingredients"],
            ["egg"]
        )

    def test_partial_ingredient_coverage(self):
        recipes = [
            {
                "id": 1,
                "name": "Egg Yolk Recipe",
                "ingredients": ["egg yolk"],
                "cooking_time": 10
            }
        ]

        results = recommend_recipes(
            ["egg"],
            recipes=recipes,
            use_ai=False
        )

        self.assertEqual(
            results[0]["ingredient_coverage"],
            0.5
        )

    def test_egg_part_matches_general_egg_partially(self):
        from embedding_recommender import ingredient_match_score

        self.assertEqual(
            ingredient_match_score("egg yolk", "egg"),
            0.5
        )

        self.assertEqual(
            ingredient_match_score("egg white", "egg"),
            0.5
        )

        self.assertEqual(
            ingredient_match_score("egg yolk", "egg white"),
            0.0
        )

if __name__ == "__main__":
    unittest.main()
