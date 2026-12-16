"""Flask backend for the AI Recipe Recommender.

Bu dosya frontend (HTML/JS) ile öneri algoritmasını (recommender.py) birbirine bağlar.

API özeti (ayrıntı: docs/api_contract.md):
    GET  /api/health      -> sunucu çalışıyor mu?
    GET  /api/categories  -> filtrede gösterilecek kategori listesi
    POST /api/recommend   -> malzemelere göre tarif önerisi
"""

from flask import Flask, jsonify, render_template, request

from data_processing import clean_recipes, load_recipes
from recommender import recommend_recipes

# ---------------------------------------------------------------------------
# Ayarlar
# ---------------------------------------------------------------------------

MAX_INGREDIENTS = 50          # bir istekte en fazla kaç malzeme
MAX_INGREDIENT_LENGTH = 60    # bir malzeme adı en fazla kaç karakter

# Vegan / vejetaryen filtresi için basit anahtar kelime listeleri.
# (Veri setinde "vegan" alanı olmadığı için malzeme adına bakıyoruz.)
MEAT_WORDS = {
    "chicken", "beef", "meat", "pork", "lamb", "turkey", "ham", "bacon",
    "sausage", "fish", "tuna", "salmon", "shrimp", "anchovy", "anchovies",
}
ANIMAL_PRODUCT_WORDS = {
    "egg", "eggs", "cheese", "milk", "butter", "cream", "honey",
    "mayonnaise", "yogurt", "yoghurt", "gelatin",
}


# ---------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# ---------------------------------------------------------------------------

class ApiError(Exception):
    """Kullanıcıya düzgün bir hata mesajı döndürmek için kullanılır."""

    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def error_response(code, message, status):
    """Tüm hatalar aynı JSON biçiminde döner."""
    return jsonify({"error": {"code": code, "message": message}}), status


def _words(ingredient):
    return set(ingredient.lower().split())


def is_vegetarian(recipe):
    """Tarifte et / balık yoksa True."""
    return not any(_words(i) & MEAT_WORDS for i in recipe.get("ingredients", []))


def is_vegan(recipe):
    """Tarifte et, balık ve hayvansal ürün yoksa True."""
    if not is_vegetarian(recipe):
        return False
    return not any(
        _words(i) & ANIMAL_PRODUCT_WORDS for i in recipe.get("ingredients", [])
    )


def parse_ingredients(value):
    """Gelen malzemeleri kontrol edip temiz bir listeye çevirir.

    Hem ["egg", "cheese"] hem de "egg, cheese" kabul edilir.
    """
    if value is None:
        raise ApiError("missing_ingredients", "'ingredients' alanı zorunludur.")

    if isinstance(value, str):
        value = value.split(",")

    if not isinstance(value, list):
        raise ApiError(
            "invalid_ingredients",
            "'ingredients' bir liste (veya virgülle ayrılmış metin) olmalıdır.",
        )

    cleaned = []
    for item in value:
        if not isinstance(item, str):
            raise ApiError(
                "invalid_ingredients", "Her malzeme metin (string) olmalıdır."
            )
        item = " ".join(item.split()).lower()
        if not item:
            continue
        if len(item) > MAX_INGREDIENT_LENGTH:
            raise ApiError(
                "invalid_ingredients",
                f"Bir malzeme adı en fazla {MAX_INGREDIENT_LENGTH} karakter olabilir.",
            )
        if item not in cleaned:
            cleaned.append(item)

    if not cleaned:
        raise ApiError("empty_ingredients", "En az bir malzeme girmelisiniz.")

    if len(cleaned) > MAX_INGREDIENTS:
        raise ApiError(
            "too_many_ingredients",
            f"En fazla {MAX_INGREDIENTS} malzeme girilebilir.",
        )

    return cleaned


def parse_max_time(value):
    """max_cooking_time alanını kontrol eder (boşsa None döner)."""
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ApiError(
            "invalid_max_cooking_time",
            "'max_cooking_time' bir sayı (dakika) olmalıdır.",
        )
    if value <= 0:
        raise ApiError(
            "invalid_max_cooking_time",
            "'max_cooking_time' sıfırdan büyük olmalıdır.",
        )
    return value


def parse_flag(data, name):
    """vegan / vegetarian gibi true-false alanlarını kontrol eder."""
    value = data.get(name, False)
    if value is None:
        return False
    if not isinstance(value, bool):
        raise ApiError(f"invalid_{name}", f"'{name}' true veya false olmalıdır.")
    return value


def format_recipe(recipe):
    """Algoritmanın çıktısından frontend'in ihtiyacı olan alanları seçer."""
    return {
        "name": recipe.get("name"),
        "category": recipe.get("category"),
        "servings": recipe.get("servings"),
        "cooking_time": recipe.get("cooking_time"),
        "instructions": recipe.get("instructions"),
        "ingredients": recipe.get("ingredients", []),
        "matching_ingredients": recipe.get("matching_ingredients", []),
        "missing_ingredients": recipe.get("missing_ingredients", []),
        "match_percentage": recipe.get("match_percentage"),
        "is_complete": recipe.get("is_complete"),
        "recommendation_score": recipe.get("recommendation_score"),
        "is_vegetarian": is_vegetarian(recipe),
        "is_vegan": is_vegan(recipe),
    }


# ---------------------------------------------------------------------------
# Uygulama fabrikası
# ---------------------------------------------------------------------------

def create_app(recipes=None, use_ai=True):
    """Flask uygulamasını oluşturur.

    recipes : test için hazır tarif listesi verilebilir (None ise recipes.json okunur)
    use_ai  : False ise embedding modeli kullanılmaz (testler için hızlı)
    """
    app = Flask(__name__)
    app.json.ensure_ascii = False  # Türkçe karakterler bozulmasın

    if recipes is None:
        recipes = clean_recipes(load_recipes())

    app.config["RECIPES"] = recipes
    app.config["USE_AI"] = use_ai

    def get_recipes():
        data = app.config["RECIPES"]
        if not data:
            raise ApiError(
                "data_unavailable",
                "Tarif verisi yüklenemedi. recipes.json dosyasını kontrol edin.",
                503,
            )
        return data

    def run_recommendation(ingredients, max_time=None, category=None,
                           vegetarian=False, vegan=False):
        """Filtreleri uygular, algoritmayı çalıştırır, sonucu döndürür."""
        candidates = get_recipes()

        if category:
            known = {r["category"].lower(): r["category"] for r in candidates}
            if category.strip().lower() not in known:
                raise ApiError(
                    "invalid_category",
                    "Bilinmeyen kategori. Geçerli kategoriler: "
                    + ", ".join(sorted(known.values())),
                )
            candidates = [
                r for r in candidates
                if r["category"].lower() == category.strip().lower()
            ]

        if vegan:
            candidates = [r for r in candidates if is_vegan(r)]
        elif vegetarian:
            candidates = [r for r in candidates if is_vegetarian(r)]

        if not candidates:
            return []

        try:
            results = recommend_recipes(
                ingredients,
                max_cooking_time=max_time,
                recipes=candidates,
                use_ai=app.config["USE_AI"],
            )
        except Exception:  # algoritma beklenmedik şekilde patlarsa
            app.logger.exception("Öneri algoritması hata verdi")
            raise ApiError(
                "recommendation_failed",
                "Öneri hesaplanırken bir hata oluştu.",
                500,
            )

        return [format_recipe(r) for r in results]

    # ----------------------------- Sayfa ----------------------------------

    @app.route("/", methods=["GET", "POST"])
    def index():
        """Ana sayfa. (Frontend tamamlanınca fetch ile /api/recommend'i kullanacak.)"""
        recipes_out = []
        ingredients_input = ""

        if request.method == "POST":
            ingredients_input = request.form.get("ingredients", "")
            try:
                ingredients = parse_ingredients(ingredients_input)
                recipes_out = run_recommendation(ingredients)
            except ApiError:
                recipes_out = []  # hatalı girdide boş sonuç göster

        return render_template(
            "index.html",
            recipes=recipes_out,
            ingredients_input=ingredients_input,
        )

    # ------------------------------ API -----------------------------------

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "recipe_count": len(app.config["RECIPES"])})

    @app.get("/api/categories")
    def categories():
        cats = sorted({r["category"] for r in get_recipes()})
        return jsonify({"categories": cats})

    @app.post("/api/recommend")
    def recommend():
        data = request.get_json(silent=True)
        if data is None:
            raise ApiError(
                "invalid_json",
                "İstek gövdesi geçerli bir JSON olmalıdır "
                "(Content-Type: application/json).",
            )
        if not isinstance(data, dict):
            raise ApiError("invalid_json", "JSON bir nesne ({...}) olmalıdır.")

        ingredients = parse_ingredients(data.get("ingredients"))
        max_time = parse_max_time(data.get("max_cooking_time"))
        category = data.get("category")
        if category is not None and not isinstance(category, str):
            raise ApiError("invalid_category", "'category' metin olmalıdır.")
        vegetarian = parse_flag(data, "vegetarian")
        vegan = parse_flag(data, "vegan")

        results = run_recommendation(
            ingredients,
            max_time=max_time,
            category=category or None,
            vegetarian=vegetarian,
            vegan=vegan,
        )
        return jsonify({"count": len(results), "recipes": results})

    # --------------------------- Hata yönetimi ----------------------------

    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return error_response(err.code, err.message, err.status)

    @app.errorhandler(404)
    def handle_404(_err):
        return error_response("not_found", "Böyle bir adres yok.", 404)

    @app.errorhandler(405)
    def handle_405(_err):
        return error_response(
            "method_not_allowed", "Bu adres bu istek türünü desteklemiyor.", 405
        )

    @app.errorhandler(500)
    def handle_500(_err):
        return error_response("server_error", "Sunucuda beklenmedik bir hata oluştu.", 500)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
