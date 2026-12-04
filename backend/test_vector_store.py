import uuid

from app.services.embedding_service import embed_text
from app.services.vector_store import store_embedding, collection

text = "Employees are entitled to 20 days of annual leave."

embedding = embed_text(text)

store_embedding(
    document_id="test-document",
    chunk_id=str(uuid.uuid4()),
    text=text,
    embedding=embedding
)

print("Embedding stored successfully!")
print("Total records:", collection.count())
print(
    "Resume chunks:",
    collection.get(
        where={
            "document_id": "f8ade271-3ae3-4453-9db9-359ccf2bd197"
        }
    )["ids"]
)
