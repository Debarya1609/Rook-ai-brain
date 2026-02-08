import os
from dotenv import load_dotenv, find_dotenv

# Force load environment variables here as well to be safe
load_dotenv(find_dotenv())

class LLMSettings:
    """
    Central LLM configuration.
    """
    # Options: "openrouter", "gemini"
    # Defaults to gemini if not specified in .env
    PROVIDER = os.getenv("LLM_PROVIDER", "gemini")

    # ---- OpenRouter config ----
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_MODEL = "google/gemini-2.0-flash-001" # Updated to Flash 2.0

    # ---- Gemini native config ----
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = "gemini-2.0-flash" # Updated for final submission efficiency

    # ---- Common settings ----
    TEMPERATURE = 0.3   
    MAX_TOKENS = 4096