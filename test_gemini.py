import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key is not found")

client = genai.Client(api_key=api_key)

print("Available Genai models:\n")

for model in client.models.list():
    if "generateContent" in (model.supported_actions or []):
        print(model.name)



model_name = os.getenv("GEMINI_MODEL")

if not model_name:
    raise ValueError("Gemini model is not configured")

question = input("\nYou: ")

response = client.models.generate_content(
    model=model_name,
    contents=question
)

print("\nAI:", response.text)