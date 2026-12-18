"""Test ayarları.

sentence-transformers (yapay zeka modeli) kurulu değilse sahte (fake) bir
sürüm yüklenir. Böylece entegrasyon testleri internetsiz ve hızlı çalışır.
Testlerde zaten use_ai=False kullanıldığı için gerçek modele gerek yoktur.
"""

import sys
import types
from pathlib import Path

import pytest

# Proje ana klasörünü import yoluna ekle (app.py, recommender.py burada)
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    import sentence_transformers  # noqa: F401
except ImportError:
    fake = types.ModuleType("sentence_transformers")

    class _FakeModel:
        def __init__(self, *args, **kwargs):
            pass

        def encode(self, *args, **kwargs):
            return 0.0

    class _FakeScore:
        def item(self):
            return 0.0

    fake.SentenceTransformer = _FakeModel
    fake.util = types.SimpleNamespace(cos_sim=lambda *a, **k: _FakeScore())
    sys.modules["sentence_transformers"] = fake


from app import create_app  # noqa: E402  (stub'dan sonra import edilmeli)

TEST_RECIPES = [
    {
        "name": "Cheese Omelette",
        "ingredients": ["egg", "cheese"],
        "instructions": "Beat the eggs, add cheese, cook in a pan.",
        "cooking_time": 10,
        "category": "Breakfast",
        "servings": 1,
    },
    {
        "name": "Tomato Pasta",
        "ingredients": ["tomato", "pasta", "olive oil"],
        "instructions": "Cook the pasta and mix with tomato sauce.",
        "cooking_time": 20,
        "category": "Main Course",
        "servings": 2,
    },
    {
        "name": "Chicken Salad",
        "ingredients": ["chicken", "lettuce", "tomato"],
        "instructions": "Cook the chicken and mix with vegetables.",
        "cooking_time": 25,
        "category": "Salad",
        "servings": 2,
    },
    {
        "name": "Fruit Salad",
        "ingredients": ["apple", "banana", "orange"],
        "instructions": "Chop the fruits and mix them.",
        "cooking_time": 5,
        "category": "Salad",
        "servings": 2,
    },
]


@pytest.fixture()
def client():
    app = create_app(recipes=TEST_RECIPES, use_ai=False)
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture()
def empty_client():
    """Tarif verisi hiç yüklenememiş durumu."""
    app = create_app(recipes=[], use_ai=False)
    app.config["TESTING"] = True
    return app.test_client()
