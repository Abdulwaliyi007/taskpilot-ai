import os
import aisuite as ai
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

# Retrieve and clean the API key
api_key = os.getenv("GROQ_API_KEY", "").strip()

if not api_key:
    raise ValueError("Groq API key is missing")

os.environ["GROQ_API_KEY"] = api_key

# Initialize aisuite
client = ai.Client()

# Define the conversation
messages = [
    {
        "role": "system",
        "content": "You are TaskPilot, an intelligent AI project manager."
    },
    {
        "role": "user",
        "content": "Break down building an AI portfolio into 5 milestones."
    }
]

# Generate an AI response
try:
    response = client.chat.completions.create(
        model="groq:openai/gpt-oss-20b",
        messages=messages
    )

    print(response.choices[0].message.content)

except Exception as error:
    print("Request failed:", type(error).__name__)