# AI/ML Integration Research

## 1. What is Sentence Transformers?

Sentence Transformers is a Python library used to convert text into numerical vector representations called embeddings.

These embeddings help computers measure semantic similarities between texts.

In this project, Sentence Transformers is used to represent recipe information as embeddings and compare recipes with user-provided search queries.

## 2. Selected Embedding Model

The project uses the `all-MiniLM-L6-v2` model from Sentence Transformers.

This model was selected because:

- It supports semantic text similarity.
- It can generate embeddings locally.
- It does not require a paid API.
- It is suitable for comparing English text.

The model generates a 384-dimensional vector for each recipe.

## 3. Embedding Input Fields

The following recipe fields are combined to create embedding text:

- `name`
- `ingredients`
- `summary`
- `instructions`
- `category`

The `cooking_time` and `servings` fields are stored separately as metadata and can be used for filtering.

The cleaned English recipe title is used as the recipe name, while the original title is preserved separately.

## 4. Data Processing Integration

The project uses two main modules:

### data_loader.py

It performs the following operations:

- Loads English and structured recipe data from JSONL files.
- Matches recipes using their IDs.
- Extracts and normalizes ingredient names.
- Calculates total cooking time when preparation and cooking times are available.
- Loads the processed dataset from `recipes_cleaned.json`.

### data_processing.py

It performs the following operations:

- Cleans and standardizes recipe information.
- Removes unnecessary spaces.
- Removes duplicate ingredients within a recipe.
- Converts recipe instructions into text.
- Selects likely English titles from bilingual recipe names.
- Preserves original recipe titles and recipe IDs.
- Marks uncertain titles for manual review.
- Applies explicitly defined spelling corrections.
- Prepares embedding text using `prepare_embedding_text()`.

The original JSONL source files are preserved and are not overwritten by the cleaning process.

## 5. Embedding Workflow

The embedding workflow consists of the following steps:

1. Load source recipe data using `data_loader.py`.
2. Clean and standardize the recipe data using `data_processing.py`.
3. Save the processed recipes in `recipes_cleaned.json`.
4. Prepare embedding text using `prepare_embedding_text()`.
5. Load the `all-MiniLM-L6-v2` model.
6. Generate embeddings for recipe information.
7. Save generated vectors in `recipe_embeddings.npy`.
8. Load stored embeddings for similarity searches.
9. Convert user search queries into embeddings.
10. Calculate cosine similarity between query and recipe embeddings.
11. Return the most similar recipes.

## 6. Dataset and Embedding Statistics

- Total cleaned recipes: 1,561
- Embedding model: `all-MiniLM-L6-v2`
- Embedding dimensions: 384
- Expected embedding matrix shape for the complete dataset: `(1561, 384)`
- Embedding file: `recipe_embeddings.npy`
- Similarity method: Cosine Similarity
- Recipe language: English

The embedding matrix dimensions depend on the number of recipes successfully processed during embedding generation.

## 7. Similarity Testing

The similarity search implementation can be tested using `test_similarity.py`.

The system accepts user-provided recipe names or ingredient descriptions.

It converts the search query into an embedding and compares it with stored recipe embeddings.

The most similar recipes are returned based on cosine similarity.

## 8. Main Application Integration

The Flask application uses the cleaned recipe dataset through `load_cleaned_recipes()` in `data_loader.py`.

The application exposes recommendation endpoints that allow the frontend to request recipe recommendations using user-provided ingredients.

The embedding similarity functionality is integrated through the recommendation system.

## 9. Project Scope

The embedding approach improves recipe recommendations by considering semantic similarities between recipe information and user-provided search queries.

The embedding implementation and supporting modules include:

- `generate_embeddings.py`
- `test_similarity.py`
- `data_processing.py`
- `data_loader.py`
- `embedding_recommender.py`

The current implementation uses a local embedding model and does not require a paid external AI API.

Further changes to the main recommendation algorithm are coordinated with the team member responsible for that component.