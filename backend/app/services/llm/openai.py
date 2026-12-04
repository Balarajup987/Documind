from openai import OpenAI

from app.core.config import settings
from app.services.llm.base import BaseLLM


class OpenAILLM(BaseLLM):

    def __init__(self):
        self.client = OpenAI(
            api_key=settings.OPENAI_API_KEY
        )

        self.model = "gpt-4.1-mini"

    def generate(self, prompt: str, system_prompt: str) -> str:

        response = self.client.responses.create(
            model=self.model,
            instructions=system_prompt,
            input=prompt
        )

        return response.output_text