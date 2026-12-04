
from contextlib import asynccontextmanager
from app.services.auth_service import initialize_auth_db
from app.api.routes.auth import router as auth_router

from fastapi import FastAPI, Depends
from app.api.dependencies import get_current_user

from app.api.routes.chat import router as chat_router
from app.api.routes.documents import router as documents_router
from app.services.chat_history_service import (
    initialize_chat_history_db,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create chat-history tables when the backend starts.
    initialize_chat_history_db()
    initialize_auth_db()
    
    yield


app = FastAPI(
    title="Enterprise Knowledge Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(
    chat_router,
    prefix="/api/v1",
    tags=["AI Chat"],
)

app.include_router(
    chat_router,
    prefix="/api/v1",
    tags=["AI Chat"],
    dependencies=[Depends(get_current_user)],
)

app.include_router(
    documents_router,
    prefix="/api/v1/documents",
    tags=["Documents"],
    dependencies=[Depends(get_current_user)],
)

app.include_router(
    auth_router,
    prefix="/api/v1/auth",
    tags=["Authentication"],
)


@app.get("/")
def home():
    return {
        "message": "Enterprise Knowledge Intelligence Platform"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }
