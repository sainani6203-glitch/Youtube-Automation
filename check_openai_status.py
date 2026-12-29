import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

def check_status():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ OpenAI API Key not found in .env")
        return

    client = OpenAI(api_key=api_key)
    try:
        # Simple test call
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Say hello!"}],
            max_tokens=5
        )
        print("✅ OpenAI API Key is VALID.")
        print(f"Model used: gpt-4o-mini")
        print(f"Response: {response.choices[0].message.content.strip()}")
    except Exception as e:
        print(f"❌ OpenAI API Key check failed: {e}")

if __name__ == "__main__":
    check_status()
