# Recipe Dataset - Data Source Documentation

## 1. Dataset Overview

The AI Recipe Recommender project uses a recipe dataset containing 1,561 recipes.

The dataset is used for recipe recommendation, ingredient-based search, data processing, and AI-based similarity calculations.

## 2. Data Source

The project uses data obtained from the Open Recipe Corpus.

The dataset includes recipe information collected from Wikibooks recipe sources.

Source repository:

https://github.com/open-recipe-corpus/open-recipe-corpus

The original source files are stored in the `dataset/` directory.

The dataset files used in this project are:

- `dataset/recipes.jsonl`
- `dataset/en.jsonl`

Original source attribution and licensing information must be preserved when redistributing the dataset.

## 3. Dataset Structure

The cleaned recipe data contains the following fields:

| Field | Description |
|---|---|
| id | Unique recipe identifier |
| name | Cleaned English recipe title |
| original_name | Original recipe title from the source |
| title_needs_review | Indicates whether the title requires manual review |
| ingredients | List of normalized ingredient names |
| summary | Short recipe description |
| instructions | Recipe preparation instructions |
| cooking_time | Total preparation and cooking time in minutes |
| category | Recipe category |
| servings | Number of servings |
| cuisine | Cuisine information, when available |
| allergens | List of allergens, when available |
| tags | Recipe tags, when available |

Recipe IDs are preserved during processing to maintain consistent recipe identification.

## 4. Data Format

The original source data is stored in JSONL format.

The processed recipe dataset is stored in JSON format.

Files:

- `dataset/recipes.jsonl`
- `dataset/en.jsonl`
- `recipes_cleaned.json`
- `titles_to_review.json`

Each line in the JSONL files represents a separate JSON record.

The `recipes_cleaned.json` file contains a list of cleaned recipe objects.

The `titles_to_review.json` file contains recipe titles that require additional manual verification.

## 5. Data Loading and Processing

The project uses two main Python modules:

### data_loader.py

Responsible for:

- Reading the original JSONL files.
- Matching English recipe records with metadata using recipe IDs.
- Extracting ingredient names.
- Calculating total cooking time.
- Loading the processed dataset from `recipes_cleaned.json`.

### data_processing.py

Responsible for:

- Cleaning and standardizing recipe information.
- Normalizing ingredient names.
- Converting recipe instructions into readable text.
- Selecting the most likely English title from bilingual recipe names.
- Preserving original recipe names.
- Marking uncertain titles for manual review.
- Applying explicitly defined spelling corrections.
- Validating cooking time and serving information.
- Preserving recipe IDs and available metadata.
- Saving the cleaned dataset separately without modifying original source files.

Recipes with missing cooking time or serving information are retained whenever the other required recipe information is valid.

## 6. Dataset Statistics

Latest processing results:

- Total loaded recipes: 1,561
- Total cleaned recipes: 1,561
- Recipes removed: 0
- Titles marked for manual review: 295
- Recipes without cooking time: 149
- Recipes with available cooking time: 1,412

The title review flag identifies recipes whose English title selection may require additional verification. It does not necessarily indicate an incorrect title.

## 7. Embedding Preparation

The project uses the Sentence Transformers library to convert recipe information into numerical vectors.

The model used is:

`sentence-transformers/all-MiniLM-L6-v2`

Each recipe is represented by a 384-dimensional embedding vector.

Recipe text can include:

- Recipe name
- Ingredients
- Summary
- Instructions
- Category

The generated embeddings are used to calculate semantic similarity between recipes and user ingredient information.

## 8. Dataset Limitations

- Some recipes do not contain cooking time information.
- Some recipe titles require manual verification.
- Automated title selection is based on language indicators and known vocabulary; it is not a full translation system.
- Spelling corrections are limited to explicitly defined replacements.
- Recipe similarity scores do not guarantee that two recipes are interchangeable.
- The dataset is limited by the information available in its original sources.
- Original source licensing and attribution requirements must be respected.
  
- ## 9. Recipe Photos

The recipe photos in `static/images/recipes/` were collected through web
image search (Google Images) for educational purposes only. They are not
licensed for redistribution, and the original owners keep their rights.
