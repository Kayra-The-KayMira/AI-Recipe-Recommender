# API Sözleşmesi (Backend ↔ Frontend)

Backend: Flask (`app.py`). Tüm yanıtlar JSON'dur. Sunucu varsayılan olarak `http://127.0.0.1:5000` adresinde çalışır.

## 1. `POST /api/recommend`  — Tarif öner

**İstek** (`Content-Type: application/json`):

```json
{
  "ingredients": ["egg", "cheese", "tomato"],
  "max_cooking_time": 20,
  "category": "Breakfast",
  "vegetarian": true,
  "vegan": false
}
```

| Alan | Zorunlu | Tür | Açıklama |
|---|---|---|---|
| `ingredients` | Evet | liste (veya virgülle ayrılmış metin) | En fazla 50 malzeme, her biri en fazla 60 karakter |
| `max_cooking_time` | Hayır | sayı (dakika) | 0'dan büyük olmalı |
| `category` | Hayır | metin | `/api/categories` içindeki değerlerden biri (büyük/küçük harf fark etmez) |
| `vegetarian` | Hayır | true/false | Et ve balık içermeyen tarifler |
| `vegan` | Hayır | true/false | Et, balık, yumurta, süt ürünü, bal içermeyen tarifler (`vegetarian`'dan güçlüdür) |

**Başarılı yanıt (200):**

```json
{
  "count": 1,
  "recipes": [
    {
      "name": "Cheese Omelette",
      "category": "Breakfast",
      "servings": 1,
      "cooking_time": 10,
      "instructions": "Beat the eggs, add cheese, and cook in a pan.",
      "ingredients": ["egg", "cheese"],
      "matching_ingredients": ["cheese", "egg"],
      "missing_ingredients": [],
      "match_percentage": 100.0,
      "is_complete": true,
      "recommendation_score": 92.5,
      "is_vegetarian": true,
      "is_vegan": false
    }
  ]
}
```

- Tarifler en iyi eşleşmeden en kötüye doğru **sıralı** gelir.
- Eşleşen tarif yoksa `{"count": 0, "recipes": []}` döner (hata değildir).

## 2. `GET /api/categories` — Kategori listesi

```json
{ "categories": ["Breakfast", "Dessert", "Drink", "Lunch", "Main Course", "Salad", "Side Dish", "Snack", "Soup"] }
```

## 3. `GET /api/health` — Sunucu kontrolü

```json
{ "status": "ok", "recipe_count": 20 }
```

## Hata biçimi

Her hata aynı biçimde döner:

```json
{ "error": { "code": "empty_ingredients", "message": "En az bir malzeme girmelisiniz." } }
```

Frontend, kullanıcıya `message` alanını gösterebilir.

| HTTP | `code` | Ne zaman |
|---|---|---|
| 400 | `invalid_json` | Gövde JSON değil / bozuk |
| 400 | `missing_ingredients` | `ingredients` hiç gönderilmedi |
| 400 | `empty_ingredients` | Liste boş veya sadece boşluk |
| 400 | `invalid_ingredients` | Liste/metin değil, ya da içinde metin olmayan öğe var |
| 400 | `too_many_ingredients` | 50'den fazla malzeme |
| 400 | `invalid_max_cooking_time` | Sayı değil ya da 0 veya negatif |
| 400 | `invalid_category` | Bilinmeyen kategori |
| 400 | `invalid_vegetarian` / `invalid_vegan` | true/false değil |
| 404 | `not_found` | Böyle bir adres yok |
| 405 | `method_not_allowed` | Yanlış istek türü (ör. `/api/recommend`'e GET) |
| 500 | `recommendation_failed` | Algoritma beklenmedik hata verdi |
| 503 | `data_unavailable` | `recipes.json` yüklenemedi |

## Frontend için JS örneği

```js
async function getRecipes(ingredients, filters = {}) {
  const response = await fetch("/api/recommend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ingredients, ...filters }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error.message);   // kullanıcıya göster
  }
  return data.recipes;
}
```
