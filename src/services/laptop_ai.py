import google.generativeai as genai

from src.core.config import GOOGLE_API_KEY

genai.configure(api_key=GOOGLE_API_KEY)
MODEL = genai.GenerativeModel("models/gemini-3-flash-preview")


def get_embedding(text: str) -> list[float]:
    result = genai.embed_content(
        model="models/gemini-embedding-001",
        content=text,
        task_type="retrieval_query",
        output_dimensionality=768,
    )
    return result["embedding"]


def generate_advice(prompt: str) -> str:
    response = MODEL.generate_content(prompt)
    return response.text