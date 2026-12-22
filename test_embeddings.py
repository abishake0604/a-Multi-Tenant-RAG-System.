
from app.rag.embeddings import generate_embeddings


texts = [
    "Customers can return products within 7 days.",
    "Refunds will be processed within 5 days.",
    "Delivery takes 3 to 5 working days."
]


embeddings = generate_embeddings(texts)

print("\nEmbedding generation successful!")

print("Total texts:", len(texts))

print("Total embeddings:", len(embeddings))

print("Embedding dimensions:", len(embeddings[0]))

print("\nFirst 10 values:")

print(embeddings[0][:10])
