
from fastapi import HTTPException

from app.services.embedding_service import embed_text
from app.services.vector_store import search_similar, collection
from app.services.llm.groq import GroqLLM


def generate_rag_response(
    question: str,
    document_id: str,
    user_id: str,
    chat_history=None
):
    # 1. Check whether this document belongs to the logged-in user.
    document = collection.get(
        where={
            "$and": [
                {"document_id": document_id},
                {"user_id": user_id}
            ]
        },
        limit=1
    )
    print("\n========== RAG DEBUG ==========")
    print("RAG USER ID:", user_id)
    print("RAG DOCUMENT ID:", document_id)
    print("MATCHED CHUNKS:", len(document["ids"]))
    print("================================")

    if not document["ids"]:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # 2. Prepare conversation history.
    history_text = ""

    if chat_history:
        recent_history = chat_history[-6:]

        history_text = "\n".join(
            f"{message.role}: {message.content}"
            for message in recent_history
        )

    # 3. Initialize LLM.
    llm = GroqLLM()

    # 4. Rewrite follow-up question.
    search_query = llm.generate(
        prompt=f"""
Conversation History:
{history_text}

Current Question:
{question}

Rewrite the current question as a clear, standalone question
that can be used to search a document.

Return only the rewritten question.
""",
        system_prompt=(
            "You rewrite follow-up questions into "
            "standalone search queries."
        )
    )

    if not search_query or not search_query.strip():
        search_query = question

    # 5. Generate query embedding.
    query_embedding = embed_text(
        search_query,
        task_type="RETRIEVAL_QUERY"
    )

    # 6. Retrieve only this user's document chunks.
    results = search_similar(
        query_embedding=query_embedding,
        user_id=user_id,
        document_id=document_id,
        top_k=5
    )

    documents = results["documents"]

    # 7. Handle empty results.
    if not documents:
        return {
            "answer": "No relevant information found in the document.",
            "sources": []
        }

    # 8. Build source information with page citations.
    sources = []

    for index, (chunk_id, metadata, text) in enumerate(
        zip(
            results["ids"],
            results["metadatas"],
            documents
        ),
        start=1
    ):
        sources.append({
            "source_number": index,
            "chunk_id": chunk_id,
            "document_id": metadata.get("document_id", document_id),
            "filename": metadata.get("filename", "Unknown filename"),
            "page_number": metadata.get("page_number"),
            "text": text
        })

    # 9. Build context with numbered source references.
    context_parts = []

    for source in sources:
        filename = source["filename"]
        page_number = source["page_number"]

        if page_number is not None:
            source_label = (
                f"[Source {source['source_number']}: "
                f"{filename}, Page {page_number}]"
            )
        else:
            source_label = (
                f"[Source {source['source_number']}: "
                f"{filename}, Page unavailable]"
            )

        context_parts.append(
            f"{source_label}\n{source['text']}"
        )

    context = "\n\n".join(context_parts)

    # 10. System prompt.
    system_prompt = """
You are an enterprise knowledge assistant.

Answer questions using only the provided document context.

Use conversation history only to understand the user's
follow-up question.

If the answer is not available in the context,
clearly say that you don't know.

Do not invent information.

When using information from the context, cite the relevant
source number, for example [Source 1] or [Source 2].

Do not cite a source that does not support your statement.
"""

    # 11. Generate answer.
    answer = llm.generate(
        prompt=f"""
Conversation History:
{history_text}

Document Context:
{context}

Current Question:
{question}
""",
        system_prompt=system_prompt
    )

    # 12. Return answer and page-level sources.
    return {
        "answer": answer,
        "sources": sources
    }
