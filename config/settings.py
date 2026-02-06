import os


class LLMSettings:
    """
    Central LLM configuration.
    Switch provider here without touching any logic.
    """

    # Options: "openrouter", "gemini"
    PROVIDER = "openrouter"

    # ---- OpenRouter config ----
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    OPENROUTER_MODEL = "google/gemini-3-pro-preview"

    # ---- Gemini native config (for final submission) ----
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = "gemini-pro"

    # ---- Common settings ----
    TEMPERATURE = 0.3   
    MAX_TOKENS = 2048
