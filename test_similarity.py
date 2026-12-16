
import json
import numpy as np

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Tarifleri yükle
with open("recipes.json", "r", encoding="utf-8") as file:
    recipes = json.load(file)

# Embedding vektörlerini yükle
embeddings = np.load("recipe_embeddings.npy")

# Embedding modelini yükle
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def find_similar_recipes(query, top_n=5):
    """Arama metnine en çok benzeyen tarifleri bulur."""

    query_embedding = model.encode([query])

    similarities = cosine_similarity(
        query_embedding,
        embeddings
    )[0]

    top_indices = np.argsort(similarities)[::-1][:top_n]

    print(f"\nAranan ifade: {query}")
    print("\nEn benzer tarifler:")
    print("-" * 40)

    for rank, index in enumerate(top_indices, start=1):
        recipe = recipes[index]

        print(f"\n{rank}. {recipe['name']}")
        print(f"Benzerlik: {similarities[index]:.4f}")
        print(f"Malzemeler: {', '.join(recipe['ingredients'])}")


if __name__ == "__main__":

    print("AI RECIPE RECOMMENDER - BENZER TARİF ARAMA")
    print("-------------------------------------------")

    while True:
        query = input("\nAramak istediğiniz tarif veya malzemeler (çıkış için q): ")

        if query.lower().strip() == "q":
            print("Test tamamlandı!")
            break

        if not query.strip():
            print("Lütfen bir arama ifadesi girin.")
            continue

        find_similar_recipes(query)
