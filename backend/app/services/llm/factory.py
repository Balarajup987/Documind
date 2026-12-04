from app.services.llm.gemini import GeminiLLM
from app.services.llm.openai import OpenAILLM
from app.services.llm.groq import GroqLLM


class LLMFactory:

    @staticmethod
    def get_provider(provider: str):

        if provider == "gemini":
            return GeminiLLM()

        elif provider == "openai":
            return OpenAILLM()

        elif provider == "groq":
            return GroqLLM()

        else:
            raise ValueError("Unsupported provider")