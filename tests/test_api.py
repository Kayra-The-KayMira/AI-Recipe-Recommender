"""Integration tests: frontend -> Flask -> recommendation algorithm chain."""

import pytest


def post(client, body):
    return client.post("/api/recommend", json=body)


# ------------------------------ Health / categories --------------------------

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok", "recipe_count": 4}


def test_categories(client):
    r = client.get("/api/categories")
    assert r.status_code == 200
    assert r.get_json()["categories"] == ["Breakfast", "Main Course", "Salad"]


def test_index_page_loads(client):
    assert client.get("/").status_code == 200


def test_index_form_post(client):
    r = client.post("/", data={"ingredients": "egg, cheese"})
    assert r.status_code == 200
    assert b"Cheese Omelette" in r.data


# ------------------------------ Successful requests --------------------------

def test_recommend_basic(client):
    r = post(client, {"ingredients": ["egg", "cheese"]})
    assert r.status_code == 200
    body = r.get_json()
    assert body["count"] == len(body["recipes"]) >= 1
    first = body["recipes"][0]
    assert first["name"] == "Cheese Omelette"
    assert first["is_complete"] is True
    assert first["missing_ingredients"] == []
    assert first["match_percentage"] == 100.0


def test_recommend_response_fields(client):
    recipe = post(client, {"ingredients": ["egg"]}).get_json()["recipes"][0]
    expected = {
        "id", "name", "category", "cuisine", "servings", "cooking_time",
        "summary", "instructions", "ingredients", "allergens", "tags",
        "matching_ingredients", "missing_ingredients", "match_percentage",
        "is_complete", "recommendation_score", "is_vegetarian", "is_vegan",
        "image_url", "is_category_fallback",
    }
    assert set(recipe) == expected


def test_missing_ingredients_are_reported(client):
    body = post(client, {"ingredients": ["tomato"]}).get_json()
    pasta = next(x for x in body["recipes"] if x["name"] == "Tomato Pasta")
    assert pasta["missing_ingredients"] == ["olive oil", "pasta"]
    assert pasta["is_complete"] is False


def test_ingredients_as_comma_separated_text(client):
    r = post(client, {"ingredients": "Egg,  CHEESE "})
    assert r.status_code == 200
    assert r.get_json()["recipes"][0]["name"] == "Cheese Omelette"


def test_no_matching_recipe_returns_empty_list(client):
    r = post(client, {"ingredients": ["dragonfruit"]})
    assert r.status_code == 200
    assert r.get_json() == {"count": 0, "total": 0, "recipes": []}


def test_results_sorted_by_score(client):
    recipes = post(client, {"ingredients": ["tomato", "lettuce"]}).get_json()["recipes"]
    scores = [x["recommendation_score"] for x in recipes]
    assert scores == sorted(scores, reverse=True)


# ------------------------------ Filters ---------------------------------

def test_filter_max_cooking_time(client):
    recipes = post(
        client, {"ingredients": ["tomato", "egg", "apple"], "max_cooking_time": 10}
    ).get_json()["recipes"]
    assert recipes
    assert all(x["cooking_time"] <= 10 for x in recipes)


def test_filter_category(client):
    recipes = post(
        client, {"ingredients": ["tomato", "apple"], "category": "salad"}
    ).get_json()["recipes"]
    assert recipes
    assert all(x["category"] == "Salad" for x in recipes)


def test_filter_vegetarian(client):
    recipes = post(
        client, {"ingredients": ["tomato", "chicken"], "vegetarian": True}
    ).get_json()["recipes"]
    assert recipes
    assert all(x["is_vegetarian"] for x in recipes)
    assert "Chicken Salad" not in [x["name"] for x in recipes]


def test_filter_vegan(client):
    recipes = post(
        client, {"ingredients": ["egg", "cheese", "tomato", "apple"], "vegan": True}
    ).get_json()["recipes"]
    names = [x["name"] for x in recipes]
    assert "Cheese Omelette" not in names      # egg + cheese
    assert "Tomato Pasta" in names or "Fruit Salad" in names
    assert all(x["is_vegan"] for x in recipes)


def test_filters_can_be_combined(client):
    recipes = post(
        client,
        {"ingredients": ["apple", "tomato"], "category": "Salad",
         "vegan": True, "max_cooking_time": 10},
    ).get_json()["recipes"]
    assert [x["name"] for x in recipes] == ["Fruit Salad"]


# ------------------------------ Invalid requests ---------------------------

def error_code(response):
    return response.get_json()["error"]["code"]


def test_not_json(client):
    r = client.post("/api/recommend", data="egg, cheese")
    assert r.status_code == 400
    assert error_code(r) == "invalid_json"


def test_broken_json(client):
    r = client.post(
        "/api/recommend", data="{bozuk", content_type="application/json"
    )
    assert r.status_code == 400
    assert error_code(r) == "invalid_json"


def test_json_not_an_object(client):
    r = post(client, ["egg"])
    assert r.status_code == 400
    assert error_code(r) == "invalid_json"


def test_missing_ingredients(client):
    r = post(client, {})
    assert r.status_code == 400
    assert error_code(r) == "missing_ingredients"


@pytest.mark.parametrize("bad", [[], [""], ["  "], ""])
def test_empty_ingredients(client, bad):
    r = post(client, {"ingredients": bad})
    assert r.status_code == 400
    assert error_code(r) == "empty_ingredients"


@pytest.mark.parametrize("bad", [123, {"a": 1}, [1, 2], ["egg", None]])
def test_invalid_ingredients_type(client, bad):
    r = post(client, {"ingredients": bad})
    assert r.status_code == 400
    assert error_code(r) == "invalid_ingredients"


def test_too_many_ingredients(client):
    r = post(client, {"ingredients": [f"item{i}" for i in range(51)]})
    assert r.status_code == 400
    assert error_code(r) == "too_many_ingredients"


def test_ingredient_name_too_long(client):
    r = post(client, {"ingredients": ["a" * 100]})
    assert r.status_code == 400
    assert error_code(r) == "invalid_ingredients"


@pytest.mark.parametrize("bad", ["abc", -5, 0, True, [10]])
def test_invalid_max_cooking_time(client, bad):
    r = post(client, {"ingredients": ["egg"], "max_cooking_time": bad})
    assert r.status_code == 400
    assert error_code(r) == "invalid_max_cooking_time"


def test_unknown_category(client):
    r = post(client, {"ingredients": ["egg"], "category": "Space Food"})
    assert r.status_code == 400
    assert error_code(r) == "invalid_category"


def test_invalid_vegan_flag(client):
    r = post(client, {"ingredients": ["egg"], "vegan": "yes"})
    assert r.status_code == 400
    assert error_code(r) == "invalid_vegan"


def test_unknown_url(client):
    r = client.get("/api/yok")
    assert r.status_code == 404
    assert error_code(r) == "not_found"


def test_wrong_method(client):
    r = client.get("/api/recommend")
    assert r.status_code == 405
    assert error_code(r) == "method_not_allowed"


def test_no_recipe_data(empty_client):
    r = empty_client.post("/api/recommend", json={"ingredients": ["egg"]})
    assert r.status_code == 503
    assert error_code(r) == "data_unavailable"


def test_algorithm_crash_is_handled(client, monkeypatch):
    import app as app_module

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(app_module, "recommend_recipes", boom)
    r = post(client, {"ingredients": ["egg"]})
    assert r.status_code == 500
    assert error_code(r) == "recommendation_failed"


# ------------------------------ Result count (limit) ----------------------

def test_total_and_count(client):
    body = post(client, {"ingredients": ["tomato", "egg", "apple"]}).get_json()
    assert body["count"] == len(body["recipes"])
    assert body["total"] >= body["count"]


def test_limit_cuts_results_but_keeps_total(client):
    full = post(client, {"ingredients": ["tomato", "egg", "apple"]}).get_json()
    cut = post(client, {"ingredients": ["tomato", "egg", "apple"], "limit": 1}).get_json()
    assert cut["count"] == 1
    assert cut["total"] == full["total"]
    assert cut["recipes"][0]["name"] == full["recipes"][0]["name"]


@pytest.mark.parametrize("bad", ["5", 0, -1, 101, 2.5, True, [3]])
def test_invalid_limit(client, bad):
    r = post(client, {"ingredients": ["egg"], "limit": bad})
    assert r.status_code == 400
    assert error_code(r) == "invalid_limit"


# ------------------------------ Real dataset format -----------------------

def make_client(recipes, **kwargs):
    from app import create_app

    app = create_app(recipes=recipes, use_ai=False, **kwargs)
    app.config["TESTING"] = True
    return app.test_client()


def test_instruction_steps_list_becomes_text():
    """data_loader returns steps as a list; the API must return one text."""
    recipes = [{
        "id": "x:1", "name": "Rice", "ingredients": ["rice", "oil"],
        "instructions": ["Heat the oil.", "Add the rice.", "  "],
        "cooking_time": 15, "category": "dinner", "servings": 2,
    }]
    recipe = make_client(recipes).post(
        "/api/recommend", json={"ingredients": ["rice"]}
    ).get_json()["recipes"][0]
    assert recipe["instructions"] == "Heat the oil. Add the rice."


def test_missing_cooking_time_is_null_and_does_not_crash():
    recipes = [
        {"id": "a", "name": "No time", "ingredients": ["rice"],
         "instructions": ["Cook."], "cooking_time": None,
         "category": "dinner", "servings": 2},
        {"id": "b", "name": "With time", "ingredients": ["rice"],
         "instructions": ["Cook."], "cooking_time": 10,
         "category": "dinner", "servings": 2},
    ]
    client = make_client(recipes)
    body = client.post("/api/recommend", json={"ingredients": ["rice"]}).get_json()
    times = {r["name"]: r["cooking_time"] for r in body["recipes"]}
    assert times == {"No time": None, "With time": 10}
    # with a time filter, recipes with unknown time are not shown
    body = client.post(
        "/api/recommend", json={"ingredients": ["rice"], "max_cooking_time": 30}
    ).get_json()
    assert [r["name"] for r in body["recipes"]] == ["With time"]


def test_diet_filters_use_dataset_tags():
    recipes = [
        {"id": "1", "name": "Tagged vegan", "ingredients": ["rice"],
         "instructions": ["Cook."], "cooking_time": 5, "category": "lunch",
         "servings": 1, "tags": ["vegan", "vegetarian"]},
        {"id": "2", "name": "Tagged vegetarian", "ingredients": ["rice"],
         "instructions": ["Cook."], "cooking_time": 5, "category": "lunch",
         "servings": 1, "tags": ["vegetarian"]},
        {"id": "3", "name": "Untagged", "ingredients": ["rice"],
         "instructions": ["Cook."], "cooking_time": 5, "category": "lunch",
         "servings": 1, "tags": ["gluten_free"]},
    ]
    client = make_client(recipes)

    def names(**flags):
        body = client.post(
            "/api/recommend", json={"ingredients": ["rice"], **flags}
        ).get_json()
        return sorted(r["name"] for r in body["recipes"])

    assert names() == ["Tagged vegan", "Tagged vegetarian", "Untagged"]
    assert names(vegetarian=True) == ["Tagged vegan", "Tagged vegetarian"]
    assert names(vegan=True) == ["Tagged vegan"]


def test_category_filter_is_case_insensitive_with_lowercase_data():
    recipes = [{"id": "1", "name": "Soup", "ingredients": ["leek"],
                "instructions": ["Boil."], "cooking_time": 20,
                "category": "dinner", "servings": 2}]
    client = make_client(recipes)
    assert client.get("/api/categories").get_json() == {"categories": ["dinner"]}
    r = client.post("/api/recommend", json={"ingredients": ["leek"], "category": "Dinner"})
    assert r.get_json()["count"] == 1


# ------------------------------ AI candidate pool -------------------------

def test_ai_runs_only_on_best_candidates(monkeypatch):
    """The AI score is computed only for the best candidates, not for all recipes."""
    import app as app_module

    recipes = [
        {"id": str(i), "name": f"R{i}", "ingredients": ["rice", f"extra{i}"],
         "instructions": ["Cook."], "cooking_time": 10, "category": "dinner",
         "servings": 1}
        for i in range(30)
    ]
    calls = []
    real = app_module.recommend_recipes

    def spy(ingredients, max_cooking_time=None, recipes=None, use_ai=True):
        calls.append((use_ai, len(recipes)))
        return real(ingredients, max_cooking_time=max_cooking_time,
                    recipes=recipes, use_ai=False)

    monkeypatch.setattr(app_module, "recommend_recipes", spy)
    app = app_module.create_app(recipes=recipes, use_ai=True, ai_pool_size=10)
    app.config["TESTING"] = True
    body = app.test_client().post(
        "/api/recommend", json={"ingredients": ["rice"], "limit": 5}
    ).get_json()

    assert calls == [(False, 30), (True, 10)]
    assert body["count"] == 5
    assert body["total"] == 30


def test_ai_disabled_never_uses_model(monkeypatch):
    import app as app_module

    calls = []
    real = app_module.recommend_recipes

    def spy(*args, **kwargs):
        calls.append(kwargs.get("use_ai"))
        return real(*args, **kwargs)

    monkeypatch.setattr(app_module, "recommend_recipes", spy)
    app = app_module.create_app(
        recipes=[{"id": "1", "name": "A", "ingredients": ["rice"],
                  "instructions": ["Cook."], "cooking_time": 5,
                  "category": "lunch", "servings": 1}],
        use_ai=False,
    )
    app.config["TESTING"] = True
    app.test_client().post("/api/recommend", json={"ingredients": ["rice"]})
    assert calls == [False]


# ------------------------------ Real dataset --------------------------

def test_real_dataset_is_loaded_with_data_loader():
    """All recipes in the dataset/ folder must be loaded with data_loader."""
    from data_loader import load_recipes
    from app import create_app

    expected = len(load_recipes())
    real = create_app(use_ai=False).test_client()
    assert real.get("/api/health").get_json()["recipe_count"] == expected
    assert expected > 1000


def test_real_dataset_recommend_and_formats():
    from app import create_app

    real = create_app(use_ai=False).test_client()
    r = real.post("/api/recommend", json={"ingredients": ["egg", "cheese"]})
    assert r.status_code == 200
    body = r.get_json()
    assert body["count"] == 50            # default limit
    assert body["total"] > body["count"]  # the real dataset has many matches
    for recipe in body["recipes"]:
        assert isinstance(recipe["instructions"], str)
        assert recipe["cooking_time"] is None or recipe["cooking_time"] > 0


def test_real_dataset_filters():
    from app import create_app

    real = create_app(use_ai=False).test_client()
    cats = real.get("/api/categories").get_json()["categories"]
    assert "dinner" in cats and "dessert" in cats

    r = real.post("/api/recommend", json={
        "ingredients": ["egg", "flour", "sugar"], "category": "dessert",
        "vegan": True, "max_cooking_time": 60, "limit": 100,
    }).get_json()
    assert r["count"] == len(r["recipes"])
    for recipe in r["recipes"]:
        assert recipe["category"] == "dessert"
        assert recipe["is_vegan"] is True
        assert recipe["cooking_time"] <= 60


def test_real_dataset_home_page_with_search():
    from app import create_app

    real = create_app(use_ai=False).test_client()
    r = real.post("/", data={"ingredients": "egg, cheese"})
    assert r.status_code == 200
    assert b"dish-name" in r.data


def test_dataset_load_failure_gives_clear_error(monkeypatch):
    import app as app_module

    def broken():
        raise FileNotFoundError("dataset/en.jsonl is missing")

    monkeypatch.setattr(app_module, "load_recipes", broken)
    client = app_module.create_app(use_ai=False).test_client()
    r = client.post("/api/recommend", json={"ingredients": ["egg"]})
    assert r.status_code == 503
    assert error_code(r) == "data_unavailable"
# ------------------------------ Images & showcase -------------------------

def test_recipe_with_custom_slug_image_uses_own_photo(client):
    recipe = post(client, {"ingredients": ["egg", "cheese"]}).get_json()["recipes"][0]
    assert recipe["name"] == "Cheese Omelette"
    assert recipe["image_url"] == "/static/images/recipes/cheese-omelette.jpg"
    assert recipe["is_category_fallback"] is False


def test_recipe_with_mapped_id_uses_own_photo():
    recipes = [{
        "id": "plwb:56094", "name": "Greek salad (choriatiki)",
        "ingredients": ["tomato", "cucumber"], "instructions": ["Mix."],
        "cooking_time": 10, "category": "lunch", "servings": 2,
    }]
    recipe = make_client(recipes).post(
        "/api/recommend", json={"ingredients": ["tomato"]}
    ).get_json()["recipes"][0]
    assert recipe["image_url"] == "/static/images/recipes/greek-salad.jpg"
    assert recipe["is_category_fallback"] is False


def test_recipe_with_explicit_image_url_uses_own_photo():
    recipes = [
        {"id": "x:1", "name": "Remote Dish", "ingredients": ["rice"],
         "instructions": ["Cook."], "cooking_time": 10, "category": "dinner",
         "servings": 1, "image": "https://example.com/remote-dish.jpg"},
        {"id": "x:2", "name": "Broken Local Dish", "ingredients": ["rice"],
         "instructions": ["Cook."], "cooking_time": 10, "category": "dinner",
         "servings": 1, "image": "images/recipes/does-not-exist.jpg"},
    ]
    body = make_client(recipes).post(
        "/api/recommend", json={"ingredients": ["rice"]}
    ).get_json()["recipes"]
    by_name = {r["name"]: r for r in body}

    assert by_name["Remote Dish"]["image_url"] == "https://example.com/remote-dish.jpg"
    assert by_name["Remote Dish"]["is_category_fallback"] is False
    assert by_name["Broken Local Dish"]["image_url"] == "/static/images/categories/dinner.jpg"
    assert by_name["Broken Local Dish"]["is_category_fallback"] is True


def test_recipe_without_photo_uses_category_fallback():
    recipes = [{
        "id": "x:3", "name": "Plain Porridge", "ingredients": ["oats"],
        "instructions": ["Simmer."], "cooking_time": 10,
        "category": "Breakfast", "servings": 1,
    }]
    recipe = make_client(recipes).post(
        "/api/recommend", json={"ingredients": ["oats"]}
    ).get_json()["recipes"][0]
    assert recipe["image_url"] == "/static/images/categories/breakfast.jpg"
    assert recipe["is_category_fallback"] is True


def test_recipe_with_unknown_or_missing_category_uses_default_image():
    recipes = [
        {"id": "x:4", "name": "Mystery Stew", "ingredients": ["salt"],
         "instructions": ["Stir."], "cooking_time": 15,
         "category": "Space Food", "servings": 2},
        {"id": "x:5", "name": "Uncategorized Dish", "ingredients": ["salt"],
         "instructions": ["Stir."], "cooking_time": 15,
         "category": None, "servings": 2},
    ]
    body = make_client(recipes).post(
        "/api/recommend", json={"ingredients": ["salt"]}
    ).get_json()["recipes"]
    for recipe in body:
        assert recipe["image_url"] == "/static/images/categories/default.jpg"
        assert recipe["is_category_fallback"] is True


def test_real_dataset_home_page_shows_todays_specials():
    from app import FEATURED_LIMIT, create_app

    real = create_app(use_ai=False).test_client()
    r = real.get("/")
    assert r.status_code == 200
    assert b"Today's Specials" in r.data
    assert r.data.count(b'class="dish featured-dish"') == FEATURED_LIMIT
    assert b"/static/images/recipes/" in r.data
    assert b"Category preview" not in r.data


def test_real_dataset_form_post_hides_specials_and_shows_preview_badge():
    from app import create_app

    real = create_app(use_ai=False).test_client()
    r = real.post("/", data={"ingredients": "salt"})
    assert r.status_code == 200
    assert b"Category preview" in r.data
    assert b'class="dish featured-dish"' not in r.data