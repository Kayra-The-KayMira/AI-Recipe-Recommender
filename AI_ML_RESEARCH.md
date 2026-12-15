# AI/ML Integration Research

## 1. What is Sentence Transformers?

Sentence Transformers is a Python library used to convert text into numerical vector representations called embeddings.

These embeddings help computers understand semantic similarities between texts.

In this project, Sentence Transformers will be used to represent recipe information as embeddings and compare recipes with user-provided ingredients.

## 2. Selected Embedding Model

The project uses the `all-MiniLM-L6-v2` model from Sentence Transformers.

This model was selected because:

- It supports semantic text similarity.
- It can generate embeddings locally.
- It does not require a paid API.
- It is suitable for comparing English text.

The model will be used to generate vector representations of recipe information.

## 3. Embedding Input Fields

The following recipe fields will be combined to create embedding text:

- `name`
- `ingredients`
- `instructions`
- `category`

The `cooking_time` field will not be included in the embedding text.

Instead, it will be stored as separate metadata and used by the recommendation system for cooking time filtering.

## 4. Data Processing Integration

The `data_processing.py` module prepares recipe data for the embedding process.

It performs the following operations:

- Loads recipes from `recipes.json`.
- Validates recipe information.
- Cleans ingredient names.
- Removes unnecessary spaces.
- Removes duplicate ingredients.
- Prepares embedding text by combining the selected recipe fields.

The cleaned recipe data will be provided to the `embedding_recommender.py` module.

## 5. Embedding Workflow

The planned embedding workflow consists of the following steps:

1. Load recipe data from `recipes.json`.
2. Clean and validate the recipe data using `data_processing.py`.
3. Prepare embedding text for each recipe.
4. Load the `all-MiniLM-L6-v2` model.
5. Generate embeddings from the prepared recipe texts.
6. Use semantic similarity to compare recipe representations.

The embedding generation and similarity recommendation process will be handled by the `embedding_recommender.py` module.

## 6. Project Scope

The current project uses a manually created dataset containing 20 English recipes.

The embedding approach is designed to improve recipe recommendations by considering semantic similarities between recipe information and user-provided ingredients.

The embedding implementation will be integrated with the existing recommendation system in coordination with the first team member.

No paid external AI API is required for the planned local embedding approach.