
import chromadb

client = chromadb.PersistentClient(path="./chroma_db")

collection = client.get_or_create_collection(
    name="enterprise_documents"
)


def store_embedding(
    user_id: str,
    document_id: str,
    chunk_id: str,
    text: str,
    embedding: list[float],
    filename: str = "Unknown filename",
    file_hash: str = "",
    page_number: int = 1
):
    collection.add(
        ids=[chunk_id],
        documents=[text],
        embeddings=[embedding],
        metadatas=[{
            "user_id": user_id,
            "document_id": document_id,
            "filename": filename,
            "file_hash": file_hash,
            "page_number": page_number
        }]
    )


def search_similar(
    query_embedding: list[float],
    user_id: str,
    top_k: int = 3,
    document_id: str = None
):
    conditions = [
        {"user_id": user_id}
    ]

    if document_id:
        conditions.append({
            "document_id": document_id
        })

    filters = (
        conditions[0]
        if len(conditions) == 1
        else {"$and": conditions}
    )

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=filters
    )

    return {
        "documents": results["documents"][0],
        "metadatas": results["metadatas"][0],
        "ids": results["ids"][0]
    }
