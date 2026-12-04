from app.services.embedding_service import embed_text
from app.services.vector_store import search_similar

question = "What technical skills are mentioned in this resume?"

query_embedding = embed_text(
    question,
    task_type="RETRIEVAL_QUERY"
)

results = search_similar(
    query_embedding=query_embedding,
    top_k=3,
    document_id="f8ade271-3ae3-4453-9db9-359ccf2bd197"
)

print("Retrieved resume chunks:")

for document in results["documents"][0]:
    print(document)
    print("-" * 50)