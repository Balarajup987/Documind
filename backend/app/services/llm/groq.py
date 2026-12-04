
from groq import (
    Groq,
    APITimeoutError,
    APIConnectionError,
    APIStatusError,
)

from fastapi import HTTPException

from app.core.config import settings
from app.services.llm.base import BaseLLM


class GroqLLM(BaseLLM):

    def __init__(self):
        self.client = Groq(
            api_key=settings.GROQ_API_KEY,
            timeout=60.0
        )

        self.model = "openai/gpt-oss-20b"

    def generate(
        self,
        prompt: str,
        system_prompt: str
    ) -> str:

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            return response.choices[0].message.content or ""

        except APITimeoutError:
            raise HTTPException(
                status_code=504,
                detail="Groq API request timed out."
            )

        except APIConnectionError as error:
            print("GROQ CONNECTION ERROR:", repr(error))

            raise HTTPException(
                status_code=503,
                detail="Unable to connect to Groq API."
            )

        except APIStatusError as error:
            raise HTTPException(
                status_code=502,
                detail=f"Groq API error: {error.status_code}"
            )
