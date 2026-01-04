from google import genai
import os

# Option 1: Read key from env (recommended)
api_key = os.environ.get("GEMINI_API_KEY")

# Option 2: Hardcode for quick testing (NOT for production)
# api_key = "your_api_key_here"

client = genai.Client(api_key=api_key)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Suggest 5 simple habits to improve daily productivity."
)

print(response.text)
