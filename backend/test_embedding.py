from app.services.embedding_service import embed_text

text = "Employees are entitled to 20 days of annual leave."

embedding = embed_text(text)

print("Embedding generated successfully!")
print("Vector dimensions:", len(embedding))
print("First 5 values:", embedding[:5])