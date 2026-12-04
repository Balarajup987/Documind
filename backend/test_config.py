from app.core.config import settings

print("Gemini key loaded:", bool(settings.GEMINI_API_KEY))
print("OpenAI key loaded:", bool(settings.OPENAI_API_KEY))