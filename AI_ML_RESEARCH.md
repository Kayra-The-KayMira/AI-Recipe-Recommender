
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

The `cooking_time` and `servings` fields are stored separately as metadata.

They can be used by the recommendation system for filtering.

## 4. Data Processing Integration

The `data_processing.py` module prepares recipe data for the embedding process.

It performs the following operations:

- Loads structured and English recipe data from JSONL files.
- Matches recipes using their IDs.
- Cleans ingredient names.
- Removes unnecessary spaces.
- Removes duplicate ingredients within a recipe.
- Converts recipe instructions into text.
- Calculates total cooking time when available.
- Prepares embedding text by combining recipe fields.
- Checks missing information and duplicate recipes.

## 5. Embedding Workflow

The implemented embedding workflow consists of the following steps:

1. Load processed recipe data from `recipes.json`.
2. Prepare embedding text using `prepare_embedding_text()`.
3. Load the `all-MiniLM-L6-v2` model.
4. Generate embeddings for all recipes.
5. Save the generated vectors in `recipe_embeddings.npy`.
6. Load the saved embeddings for similarity searches.
7. Convert user search queries into embeddings.
8. Calculate cosine similarity between the query and recipe embeddings.
9. Return the five most similar recipes.

## 6. Dataset and Embedding Statistics

- Total processed recipes: 1,561
- Embedding model: `all-MiniLM-L6-v2`
- Embedding dimensions: 384
- Embedding matrix shape: `(1561, 384)`
- Generated embedding file: `recipe_embeddings.npy`
- Similarity method: Cosine Similarity
- Recipe language: English

## 7. Similarity Testing

The similarity search implementation is tested using `test_similarity.py`.

The system accepts user-provided recipe names or ingredient descriptions.

It converts the search query into an embedding and compares it with the stored recipe embeddings.

The five recipes with the highest similarity scores are displayed.

An initial test was performed using the query:

`rice with vegetables`

The system successfully returned five similar recipes.

## 8. Project Scope

The embedding approach improves recipe recommendations by considering semantic similarities between recipe information and user-provided search queries.

The embedding generation and similarity testing are implemented in:

- `generate_embeddings.py`
- `test_similarity.py`
- `data_processing.py`

The current implementation uses a local embedding model and does not require a paid external AI API.

Further integration with the main recommendation system will be coordinated with the first team member.
