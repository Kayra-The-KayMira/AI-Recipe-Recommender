
import json

from data_processing import prepare_embedding_text

# Tarif veri setini yükle
with open("recipes.json", "r", encoding="utf-8") as file:
    recipes = json.load(file)

print("Embedding için veri hazırlığı")
print("------------------------------")

print(f"Toplam tarif: {len(recipes)}")

# İlk 5 tarifin embedding metnini kontrol et
for recipe in recipes[:5]:

    embedding_text = prepare_embedding_text(recipe)

    print("\nTarif:", recipe["name"])
    print("Embedding metni:")
    print(embedding_text)
    print("-" * 50)
