# API Contract (Backend ↔ Frontend)

Backend: Flask (`app.py`). All responses are JSON. By default the server runs at `http://127.0.0.1:5000`.

## 1. `POST /api/recommend`: Recommend recipes

**Request** (`Content-Type: application/json`):

```json
{
  "ingredients": ["egg", "cheese", "tomato"],
  "max_cooking_time": 20,
  "category": "breakfast",
  "vegetarian": true,
  "vegan": false,
  "limit": 20
}
```

| Field | Required | Type | Description |
|---|---|---|---|
| `ingredients` | Yes | list (or comma-separated text) | At most 50 ingredients, each at most 60 characters |
| `max_cooking_time` | No | number (minutes) | Must be greater than 0. Recipes with an unknown cooking time are not shown when this filter is used |
| `category` | No | text | One of the values from `/api/categories` (case-insensitive) |
| `vegetarian` | No | true/false | Recipes tagged `vegetarian` or `vegan` in the dataset |
| `vegan` | No | true/false | Recipes tagged `vegan` in the dataset (stronger than `vegetarian`) |
| `limit` | No | integer | Maximum number of recipes to return. Between 1 and 100, default 50 |

**Successful response (200):**

```json
{
  "count": 1,
  "total": 37,
  "recipes": [
    {
      "id": "plwb:10140",
      "name": "Cheese Omelette",
      "category": "breakfast",
      "cuisine": "other",
      "servings": 1,
      "cooking_time": 10,
      "summary": "A quick omelette with cheese.",
      "instructions": "Beat the eggs. Add the cheese. Cook in a pan.",
      "ingredients": ["egg", "cheese"],
      "allergens": ["egg", "milk"],
      "tags": ["vegetarian", "quick"],
      "matching_ingredients": ["cheese", "egg"],
      "missing_ingredients": [],
      "match_percentage": 100.0,
      "is_complete": true,
      "recommendation_score": 92.5,
      "is_vegetarian": true,
      "is_vegan": false,
      "image_url": "/static/images/recipes/cheese-omelette.jpg",
      "is_category_fallback": false
    }
  ]
}
```

- `count`: how many recipes are in this response (at most `limit`). `total`: total number of matching recipes.
- Recipes are **sorted** from the best match to the worst.
- `instructions` is a single text (the cooking steps are joined).
- `cooking_time` is in minutes. It is `null` when the cooking time is unknown, so the UI must check for `null`.
- `category` is lowercase (`dinner`, `dessert`, `lunch`, `snack`, `drink`, `breakfast`, `other`).
- `image_url`: recipe photo path (custom photo when available, otherwise category fallback under `/static/images/categories/`).
- `is_category_fallback`: `false` when the recipe uses its own photo, `true` when it uses a shared category or default preview image.
- If no recipe matches, `{"count": 0, "total": 0, "recipes": []}` is returned (this is not an error).
- To keep it fast, the AI similarity score is computed only for the best ~100 candidates.

## 2. `GET /api/categories`: Category list

```json
{ "categories": ["breakfast", "dessert", "dinner", "drink", "lunch", "other", "snack"] }
```

## 3. `GET /api/health`: Server check

```json
{ "status": "ok", "recipe_count": 1561 }
```

## Error format

Every error has the same format:

```json
{ "error": { "code": "empty_ingredients", "message": "Enter at least one ingredient." } }
```

The frontend can show the `message` field to the user.

| HTTP | `code` | When |
|---|---|---|
| 400 | `invalid_json` | The body is not JSON or is broken |
| 400 | `missing_ingredients` | `ingredients` was not sent at all |
| 400 | `empty_ingredients` | The list is empty or only whitespace |
| 400 | `invalid_ingredients` | Not a list/text, or contains a non-text item |
| 400 | `too_many_ingredients` | More than 50 ingredients |
| 400 | `invalid_max_cooking_time` | Not a number, or 0 or negative |
| 400 | `invalid_limit` | `limit` is not an integer or is outside 1–100 |
| 400 | `invalid_category` | Unknown category |
| 400 | `invalid_vegetarian` / `invalid_vegan` | Not true/false |
| 404 | `not_found` | No such address |
| 405 | `method_not_allowed` | Wrong request method (e.g. GET on `/api/recommend`) |
| 500 | `recommendation_failed` | The algorithm failed unexpectedly |
| 503 | `data_unavailable` | The recipe dataset (`dataset/` folder) could not be loaded |

## JS example for the frontend

```js
async function getRecipes(ingredients, filters = {}) {
  const response = await fetch("/api/recommend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ingredients, ...filters }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error.message);   // show to the user
  }
  return data.recipes;
}
```
