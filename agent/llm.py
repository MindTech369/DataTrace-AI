import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

MODEL_NAME = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")

def get_llm():
    """الدالة اللي يستخدمها الكل للاتصال بالموديل."""
    return ChatGoogleGenerativeAI(
        model=MODEL_NAME,
        timeout=60,
        max_retries=2,
    )

if __name__ == "__main__":
    print(get_llm().invoke("Say hello in one word").text)