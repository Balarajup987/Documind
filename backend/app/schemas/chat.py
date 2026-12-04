
from typing import List, Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str



class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    document_id: str
    conversation_id: str | None = None
    chat_history: List[ChatMessage] = Field(default_factory=list)


class SourceChunk(BaseModel):
    source_number: int
    chunk_id: str
    document_id: str
    filename: str
    page_number: int | None = None
    text: str


class AskResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]


class ChatResponse(BaseModel):
    provider: str
    response: str


class ChatRequest(BaseModel):
    provider: Literal["gemini", "openai", "groq"]
    prompt: str = Field(min_length=1, max_length=10000)


# Persistent chat history schemas


class ConversationCreateRequest(BaseModel):
    title: str = "New Chat"
    document_id: str = Field(min_length=1)


class ConversationResponse(BaseModel):
    id: str
    title: str
    document_id: str | None = None
    created_at: str
    updated_at: str


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: Literal["user", "assistant"]
    content: str
    sources: list[dict] = Field(default_factory=list)
    created_at: str
