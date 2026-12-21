# User Guide

AI Recipe Recommender suggests recipes based on the ingredients you have at home.

## 1. Starting the app

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

![Home page](images/01-home.png)

## 2. Entering ingredients

Type the ingredients you have into the box at the top, **separated by commas** (e.g. `egg, cheese, tomato`), then click **Find recipes**. You can also click one of the example ingredient lists under the box to try the app quickly.

## 3. Reading the results

Recipes are sorted from the best match to the weakest. The first entry is marked **Top pick**.

Each entry looks like a restaurant menu line and shows:

- **Name and cooking time:** Joined by a dotted line, like a menu price.
- **Details:** Category, servings and a **match percentage** that tells how well the recipe fits your ingredients.
- **You have:** The ingredients you already have.
- **Missing:** The ingredients you still need, in red. If nothing is missing, the entry says "You have everything this recipe needs."

![Recipe results](images/02-results.png)

## 4. Using the filters

The three filters above the results update the list instantly:

| Filter | What it does |
|---|---|
| Cooking time | Shows recipes that take 10, 20 or 30 minutes or less |
| Category | Shows only the selected category (Breakfast, Salad, Soup...) |
| Diet | Vegetarian: no meat or fish. Vegan: no animal products |

![Filters](images/03-filters.png)

## 5. If nothing is found or something goes wrong

- **"No matching recipes found..."**: try different ingredients or loosen the filters.
- If you leave the box empty or type only commas, the page explains what is wrong.
- **"Cannot reach the server"**: make sure `python app.py` is still running.

## 6. Using it on a phone

The page adapts to small screens: the search box and button stack vertically and the menu stays a single column.

![Mobile view](images/04-mobile.png)