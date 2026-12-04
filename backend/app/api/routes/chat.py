
from fastapi import APIRouter, HTTPException, status, Depends

from app.api.dependencies import get_current_user

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    AskRequest,
    AskResponse,
    ConversationCreateRequest,
    ConversationResponse,
    MessageResponse,
)

from app.services.llm.factory import LLMFactory
from app.services.rag_service import generate_rag_response

from app.services.chat_history_service import (
    create_conversation,
    list_conversations,
    get_conversation,
    get_conversation_messages,
    delete_conversation,
    save_message,
)

router = APIRouter()


# General AI chat endpoint
@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):
    system_prompt = """
    You are an intelligent enterprise knowledge assistant.
    Answer questions clearly and accurately.
    """

    llm = LLMFactory.get_provider(request.provider)

    answer = llm.generate(
        prompt=request.prompt,
        system_prompt=system_prompt,
    )

    return ChatResponse(
        provider=request.provider,
        response=answer,
    )


# Document RAG endpoint

@router.post("/ask", response_model=AskResponse)
def ask_document(
    request: AskRequest,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["id"]
    print("\n========== CHAT DEBUG ==========")
    print("USER ID:", user_id)
    print("DOCUMENT ID:", request.document_id)
    print("CONVERSATION ID:", request.conversation_id)
    print("================================")

    # Validate conversation ownership and document association.
    if request.conversation_id:
        conversation = get_conversation(
            request.conversation_id,
            user_id
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found",
            )

        if conversation["document_id"] != request.document_id:
            raise HTTPException(
                status_code=400,
                detail="Conversation does not belong to this document",
            )

    # Generate the RAG response.
    print("Calling RAG service...")
    result = generate_rag_response(
        question=request.question,
        document_id=request.document_id,
        user_id=user_id,
        chat_history=request.chat_history,
    )

    # Save messages only after successful response.
    if request.conversation_id:
        save_message(
            conversation_id=request.conversation_id,
            user_id=user_id,
            role="user",
            content=request.question,
        )

        save_message(
            conversation_id=request.conversation_id,
            user_id=user_id,
            role="assistant",
            content=result["answer"],
            sources=result.get("sources", []),
        )

    return result


# Create a new conversation
@router.post(
    "/conversations",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_conversation(
    request: ConversationCreateRequest,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["id"]

    # Verify that the selected document belongs to this user.
    from app.services.vector_store import collection

    document = collection.get(
        where={
            "$and": [
                {"document_id": request.document_id},
                {"user_id": user_id}
            ]
        },
        limit=1
    )

    if not document["ids"]:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return create_conversation(
        user_id=user_id,
        document_id=request.document_id,
        title=request.title,
    )


# List only the current user's conversations
@router.get(
    "/conversations",
    response_model=list[ConversationResponse],
)
def get_all_conversations(
    current_user: dict = Depends(get_current_user)
):
    return list_conversations(current_user["id"])


# Get one owned conversation
@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationResponse,
)
def get_one_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    conversation = get_conversation(
        conversation_id,
        current_user["id"]
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return conversation


# Get messages from an owned conversation
@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageResponse],
)
def get_conversation_history(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["id"]

    conversation = get_conversation(
        conversation_id,
        user_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return get_conversation_messages(
        conversation_id,
        user_id
    )


# Delete an owned conversation
@router.delete("/conversations/{conversation_id}")
def remove_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    deleted = delete_conversation(
        conversation_id,
        current_user["id"]
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found",
        )

    return {
        "message": "Conversation deleted successfully",
        "conversation_id": conversation_id,
    }
