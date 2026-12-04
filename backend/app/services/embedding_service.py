from google import genai
from google.genai import types

from app.core.config import settings


client = genai.Client(
    api_key=settings.GEMINI_API_KEY
)

MODEL = "gemini-embedding-001"


def embed_text(
    text: str,
    task_type: str = "RETRIEVAL_DOCUMENT"
) -> list[float]:

    response = client.models.embed_content(
        model=MODEL,
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task_type
        )
    )

    return response.embeddings[0].values