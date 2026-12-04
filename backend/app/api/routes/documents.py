
from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    BackgroundTasks,
    Depends,
)
from pathlib import Path
import hashlib
import uuid
import logging

from app.api.dependencies import get_current_user

from app.services.document_service import extract_pages
from app.services.chunking_service import chunk_pages
from app.services.embedding_service import embed_text
from app.services.vector_store import store_embedding, collection

from app.services.document_status_service import (
    set_document_status,
    get_document_status,
    get_all_document_statuses,
    delete_document_status,
)

router = APIRouter()

logger = logging.getLogger(__name__)

# --------------------------------------------------
# FILE STORAGE CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[3]

UPLOAD_DIR = BASE_DIR / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


# --------------------------------------------------
# FILE HASH
# --------------------------------------------------

def calculate_file_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


# --------------------------------------------------
# DUPLICATE DOCUMENT CHECK
# --------------------------------------------------

def find_duplicate_document(file_hash: str, user_id: str):

    results = collection.get(
        where={"user_id": user_id},
        include=["metadatas"],
    )

    checked_documents = set()

    for metadata in results.get("metadatas", []):

        document_id = metadata.get("document_id")

        if not document_id or document_id in checked_documents:
            continue

        checked_documents.add(document_id)

        if metadata.get("file_hash") == file_hash:

            return {
                "document_id": document_id,
                "filename": metadata.get(
                    "filename",
                    "Unknown filename",
                ),
            }

    # Also check documents that have not yet been indexed.
    statuses = get_all_document_statuses(user_id)

    for document_id, status_info in statuses.items():

        if document_id in checked_documents:
            continue

        stored_path = UPLOAD_DIR / f"{document_id}.pdf"

        if stored_path.exists():

            existing_hash = calculate_file_hash(
                stored_path.read_bytes()
            )

            if existing_hash == file_hash:

                return {
                    "document_id": document_id,
                    "filename": status_info.get(
                        "filename",
                        "Unknown filename",
                    ),
                }

    return None


# --------------------------------------------------
# DOCUMENT PROCESSING
# --------------------------------------------------

def process_document(
    user_id: str,
    document_id: str,
    filename: str,
    file_hash: str,
    file_path: Path,
):

    try:

        set_document_status(
            document_id=document_id,
            user_id=user_id,
            filename=filename,
            status="processing",
        )

        pages = extract_pages(str(file_path))

        if not pages:
            raise ValueError(
                "No readable text found in this PDF"
            )

        chunks = chunk_pages(pages)

        if not chunks:
            raise ValueError(
                "No text chunks were created"
            )

        for index, chunk in enumerate(chunks):

            embedding = embed_text(chunk["text"])

            store_embedding(
                user_id=user_id,
                document_id=document_id,
                chunk_id=f"{document_id}_{index}",
                text=chunk["text"],
                embedding=embedding,
                filename=filename,
                file_hash=file_hash,
                page_number=chunk["page_number"],
            )

        set_document_status(
            document_id=document_id,
            user_id=user_id,
            filename=filename,
            status="indexed",
        )

        logger.info(
            "Document indexed successfully: %s",
            document_id,
        )

    except Exception as error:

        logger.exception(
            "Document processing failed: %s",
            document_id,
        )

        try:

            collection.delete(
                where={
                    "$and": [
                        {"document_id": document_id},
                        {"user_id": user_id},
                    ]
                }
            )

        except Exception:
            logger.exception(
                "Failed to clean document embeddings"
            )

        set_document_status(
            document_id=document_id,
            user_id=user_id,
            filename=filename,
            status="failed",
            error=str(error),
        )


# --------------------------------------------------
# UPLOAD DOCUMENT API
# --------------------------------------------------

@router.post("/upload", status_code=202)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):

    user_id = str(current_user["id"])

    # Validate filename
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required",
        )

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed",
        )

    # Read uploaded content
    content = await file.read()

    # Validate empty file
    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty",
        )

    # Validate file size
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 20 MB limit",
        )

    # Validate actual PDF signature
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file",
        )

    # Calculate file hash
    file_hash = calculate_file_hash(content)

    # Check duplicate
    try:

        duplicate = find_duplicate_document(
            file_hash,
            user_id,
        )

    except Exception:
        logger.exception("Duplicate document check failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to verify duplicate document",
        )

    if duplicate:

        raise HTTPException(
            status_code=409,
            detail={
                "message": "This PDF has already been uploaded",
                "existing_document_id": duplicate["document_id"],
                "existing_filename": duplicate["filename"],
            },
        )

    # Generate unique document ID
    document_id = str(uuid.uuid4())

    # Create storage path
    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    # Save original file
    try:

        with file_path.open("xb") as destination:
            destination.write(content)

    except OSError:

        logger.exception("File storage failed")

        raise HTTPException(
            status_code=500,
            detail="Failed to store uploaded file",
        )

    # Save document status
    try:

        set_document_status(
            document_id=document_id,
            user_id=user_id,
            filename=file.filename,
            status="processing",
        )

    except Exception:

        file_path.unlink(missing_ok=True)

        logger.exception("Document metadata storage failed")

        raise HTTPException(
            status_code=500,
            detail="Failed to save document metadata",
        )

    # Start background processing
    background_tasks.add_task(
        process_document,
        user_id,
        document_id,
        file.filename,
        file_hash,
        file_path,
    )

    return {
        "message": "Upload successful. Processing started.",
        "document_id": document_id,
        "filename": file.filename,
        "status": "processing",
        "file_size": len(content),
    }


# --------------------------------------------------
# LIST DOCUMENTS API
# --------------------------------------------------

@router.get("/")
def list_documents(
    current_user: dict = Depends(get_current_user),
):

    user_id = str(current_user["id"])

    documents = {}

    statuses = get_all_document_statuses(user_id)

    # Load document metadata
    for document_id, status_info in statuses.items():

        documents[document_id] = {
            "document_id": document_id,
            "filename": status_info.get(
                "filename",
                "Unknown filename",
            ),
            "total_chunks": 0,
            "status": status_info.get(
                "status",
                "processing",
            ),
            "error": status_info.get("error", ""),
            "file_exists": (
                UPLOAD_DIR / f"{document_id}.pdf"
            ).exists(),
        }

    # Load indexed document information
    results = collection.get(
        where={"user_id": user_id},
        include=["metadatas"],
    )

    for metadata in results.get("metadatas", []):

        document_id = metadata.get("document_id")

        if not document_id:
            continue

        if document_id not in documents:

            documents[document_id] = {
                "document_id": document_id,
                "filename": metadata.get(
                    "filename",
                    "Unknown filename",
                ),
                "total_chunks": 0,
                "status": "indexed",
                "error": "",
                "file_exists": (
                    UPLOAD_DIR / f"{document_id}.pdf"
                ).exists(),
            }

        documents[document_id]["total_chunks"] += 1

    return {
        "total_documents": len(documents),
        "documents": list(documents.values()),
    }


# --------------------------------------------------
# DELETE DOCUMENT API
# --------------------------------------------------

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
):

    user_id = str(current_user["id"])

    status_info = get_document_status(
        document_id,
        user_id,
    )

    results = collection.get(
        where={
            "$and": [
                {"document_id": document_id},
                {"user_id": user_id},
            ]
        },
        include=["metadatas"],
    )

    file_path = UPLOAD_DIR / f"{document_id}.pdf"

    file_exists = file_path.exists()

    # Check whether document exists
    if not results["ids"] and not status_info and not file_exists:

        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    # Prevent deletion during processing
    if status_info and status_info.get("status") == "processing":

        raise HTTPException(
            status_code=409,
            detail="Document is still processing. Try again later.",
        )

    # Delete embeddings
    if results["ids"]:

        collection.delete(
            ids=results["ids"],
        )

    # Delete original PDF
    if file_exists:
        file_path.unlink()

    # Delete metadata
    if status_info:
        delete_document_status(
            document_id,
            user_id,
        )

    return {
        "message": "Document deleted successfully",
        "document_id": document_id,
        "deleted_chunks": len(results["ids"]),
        "deleted_file": file_exists,
    }
