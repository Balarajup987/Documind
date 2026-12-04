
# Enterprise Knowledge Intelligence Platform

A Retrieval-Augmented Generation (RAG) application that allows users to upload PDF documents and ask questions based on their content.

## Features

- PDF document upload
- Text extraction and chunking
- Gemini-based text embeddings
- ChromaDB vector storage
- Semantic document retrieval
- Groq-powered question answering
- Source chunk references in responses
- Conversational follow-up questions
- Document listing and deletion
- Input validation and API error handling

## Technology Stack

- Python 3.11
- FastAPI
- Pydantic
- PyPDF
- Google Gemini Embeddings
- ChromaDB
- Groq API
- Uvicorn

## Project Structure

```text
enterprise-knowledge-platform/
└── backend/
    ├── app/
    │   ├── api/
    │   ├── core/
    │   ├── schemas/
    │   ├── services/
    │   └── main.py
    ├── uploads/
    ├── chroma_db/
    ├── requirements.txt
    └── .env
```

## Setup

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd enterprise-knowledge-platform
```

### 2. Create a virtual environment

```bash
cd backend
python -m venv venv
```

### 3. Activate the environment

Windows:

```bash
.\venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file inside the backend directory.

Add your API keys:

```env
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
```

Never commit real API keys to GitHub.

### 6. Start the server

```bash
python -m uvicorn app.main:app --reload
```

## API Documentation

Once the server is running, open:

- Swagger UI: http://127.0.0.1:8000/docs
- Health Check: http://127.0.0.1:8000/health

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/documents/upload` | Upload a PDF |
| GET | `/api/v1/documents/` | List uploaded documents |
| DELETE | `/api/v1/documents/{document_id}` | Delete a document |
| POST | `/api/v1/ask` | Ask questions using RAG |
| POST | `/api/v1/chat` | General AI chat |
| GET | `/health` | Check backend health |

## How RAG Works

1. The user uploads a PDF.
2. The backend extracts and splits the text into chunks.
3. Gemini generates embeddings for the chunks.
4. ChromaDB stores the embeddings and metadata.
5. The user's question is converted into an embedding.
6. Relevant chunks are retrieved from the selected document.
7. Groq generates an answer using the retrieved context.
8. The API returns the answer and source chunks.

## Important Notes

- The application currently uses a local persistent ChromaDB database.
- Uploaded PDFs are stored locally.
- API keys must be configured before running the application.
- The backend is currently designed as a local development application.
