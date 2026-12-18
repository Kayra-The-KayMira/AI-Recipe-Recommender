"""Entegrasyon testleri: frontend -> Flask -> öneri algoritması zinciri."""

import pytest


def post(client, body):
    return client.post("/api/recommend", json=body)


# ------------------------------ Sağlık / kategori --------------------------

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


# ------------------------------ Başarılı istekler --------------------------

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
        "name", "category", "servings", "cooking_time", "instructions",
        "ingredients", "matching_ingredients", "missing_ingredients",
        "match_percentage", "is_complete", "recommendation_score",
        "is_vegetarian", "is_vegan",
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
    assert r.get_json() == {"count": 0, "recipes": []}


def test_results_sorted_by_score(client):
    recipes = post(client, {"ingredients": ["tomato", "lettuce"]}).get_json()["recipes"]
    scores = [x["recommendation_score"] for x in recipes]
    assert scores == sorted(scores, reverse=True)


# ------------------------------ Filtreler ---------------------------------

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
    assert "Cheese Omelette" not in names      # yumurta + peynir
    assert "Tomato Pasta" in names or "Fruit Salad" in names
    assert all(x["is_vegan"] for x in recipes)


def test_filters_can_be_combined(client):
    recipes = post(
        client,
        {"ingredients": ["apple", "tomato"], "category": "Salad",
         "vegan": True, "max_cooking_time": 10},
    ).get_json()["recipes"]
    assert [x["name"] for x in recipes] == ["Fruit Salad"]


# ------------------------------ Hatalı istekler ---------------------------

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
    r = post(client, {"ingredients": ["egg"], "category": "Uzay Yemeği"})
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
        raise RuntimeError("patladı")

    monkeypatch.setattr(app_module, "recommend_recipes", boom)
    r = post(client, {"ingredients": ["egg"]})
    assert r.status_code == 500
    assert error_code(r) == "recommendation_failed"


# ------------------------------ Gerçek veri seti --------------------------

def test_real_dataset_loads_and_works():
    """recipes.json ile uçtan uca (AI kapalı) kontrol."""
    from app import create_app

    real = create_app(use_ai=False).test_client()
    assert real.get("/api/health").get_json()["recipe_count"] == 20
    r = real.post("/api/recommend", json={"ingredients": ["egg", "cheese"]})
    assert r.status_code == 200
    assert r.get_json()["count"] >= 1
