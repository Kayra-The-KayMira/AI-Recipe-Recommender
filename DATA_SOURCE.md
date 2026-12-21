
# Recipe Dataset - Data Source Documentation

## 1. Dataset Overview

The AI Recipe Recommender project uses a recipe dataset containing 1,561 recipes.

The dataset is used for recipe recommendation, ingredient-based search, data processing, and similarity calculations.

## 2. Data Source

The project uses data obtained from the Open Recipe Corpus.

The dataset includes recipe information collected from Wikibooks recipe sources.

Source repository:
https://github.com/open-recipe-corpus/open-recipe-corpus

The original source files are stored in the `dataset/` directory.

The dataset files used in this project are:

- `dataset/recipes.jsonl`
- `dataset/en.jsonl`

Original source attribution and licensing information should be preserved when redistributing the dataset.

## 3. Dataset Structure

The processed recipe data contains the following fields:

| Field | Description |
|---|---|
| id | Unique recipe identifier |
| name | Name of the recipe |
| ingredients | List of recipe ingredients |
| summary | Short recipe description |
| instructions | Preparation instructions |
| cooking_time | Total preparation and cooking time in minutes |
| category | Recipe category |
| servings | Number of servings |

## 4. Data Format

The original source data is stored in JSONL format.

The processed dataset is stored in JSON format.

Files:

- `dataset/recipes.jsonl`
- `dataset/en.jsonl`
- `recipes.json`

Each line in the JSONL files represents a separate JSON record.

The processed `recipes.json` file contains a list of recipe objects.

## 5. Data Cleaning and Processing

The `data_processing.py` module is responsible for loading, processing, and cleaning recipe data.

The data processing operations include:

- Reading JSONL files.
- Matching recipe records using their IDs.
- Cleaning ingredient names.
- Converting recipe instructions into text.
- Calculating total cooking time from preparation and cooking times.
- Validating serving information.
- Assigning a default category when category information is missing.
- Removing duplicate recipes.
- Checking missing recipe fields.

## 6. Dataset Statistics

- Total processed recipes: 1,561
- Duplicate recipes removed: 0
- Recipes with cooking time: 1,412
- Recipes without cooking time: 149
- Missing summaries: 0
- Missing instructions: 0
- Missing categories: 0
- Missing ingredients: 0
- Language: English
- Original format: JSONL
- Processed format: JSON

## 7. Embedding Preparation

The project uses the Sentence Transformers library to convert recipe information into numerical vectors.

The model used is:

`sentence-transformers/all-MiniLM-L6-v2`

Each recipe is represented by a 384-dimensional embedding vector.

The generated vectors are stored in:

`recipe_embeddings.npy`

These embeddings are used to calculate recipe similarity with cosine similarity.

## 8. Dataset Limitations

- Some recipes do not contain cooking time information.
- Recipe similarity scores do not guarantee that two recipes are interchangeable.
- The dataset is limited by the information available in its original sources.
- Original source licensing and attribution requirements must be respected.
  
- ## 9. Recipe Photos

The recipe photos in `static/images/recipes/` were collected through web
image search (Google Images) for educational purposes only. They are not
licensed for redistribution, and the original owners keep their rights.
