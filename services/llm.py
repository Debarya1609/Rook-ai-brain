import requests
from typing import Optional

from config.settings import LLMSettings


class LLMClient:
    """
    Unified LLM client for ROOK AI-Brain.

    - OpenRouter (Gemini via OpenRouter) for development
    - Gemini native for final submission
    """

    def __init__(self):
        self.provider = LLMSettings.PROVIDER

        if self.provider == "openrouter":
            self._validate_openrouter()
        elif self.provider == "gemini":
            self._validate_gemini()
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    # -----------------------------
    # Public interface
    # -----------------------------

    def generate(self, prompt: str) -> str:
        """
        Generate a response from the configured LLM.

        Args:
            prompt: Fully constructed prompt string

        Returns:
            Model-generated text response
        """
        if self.provider == "openrouter":
            return self._generate_openrouter(prompt)

        if self.provider == "gemini":
            return self._generate_gemini(prompt)

        raise RuntimeError("LLM provider misconfigured")

    # -----------------------------
    # OpenRouter implementation
    # -----------------------------

    def _validate_openrouter(self) -> None:
        if not LLMSettings.OPENROUTER_API_KEY:
            raise EnvironmentError("OPENROUTER_API_KEY not set")

    def _generate_openrouter(self, prompt: str) -> str:
        url = "https://openrouter.ai/api/v1/chat/completions"

        headers = {
            "Authorization": f"Bearer {LLMSettings.OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://rook-ai-brain.dev",
            "X-Title": "ROOK AI-Brain Hackathon",
        }

        payload = {
            "model": LLMSettings.OPENROUTER_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are ROOK, a consultant-grade AI marketing analyst. "
                        "Be precise, structured, and factual. Avoid fluff."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            "temperature": LLMSettings.TEMPERATURE,
            "max_tokens": LLMSettings.MAX_TOKENS,
        }

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        content = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )

        return content.strip()

    # -----------------------------
    # Gemini native implementation
    # -----------------------------

    def _validate_gemini(self) -> None:
        if not LLMSettings.GEMINI_API_KEY:
            raise EnvironmentError("GEMINI_API_KEY not set")

    def _generate_gemini(self, prompt: str) -> str:
        """
        Placeholder for Gemini native SDK.

        This will be implemented right before final submission.
        """
        raise NotImplementedError(
            "Gemini native provider not enabled yet. "
            "Switch PROVIDER to 'openrouter' for development."
        )
