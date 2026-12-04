from google import genai

from app.core.config import settings
from app.services.llm.base import BaseLLM


class GeminiLLM(BaseLLM):

    def __init__(self):
        self.client = genai.Client(
            api_key=settings.GEMINI_API_KEY
        )

        self.model = "gemini-3.8-flash"

    def generate(self, prompt: str, system_prompt: str) -> str:

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config={
                "system_instruction": system_prompt
            }
        )

        return response.text