import os
import requests
import json
from google import genai
from config.settings import LLMSettings

class LLMClient:
    def __init__(self):
        self.provider = LLMSettings.PROVIDER
        self.gemini_client = None

        if self.provider == "openrouter":
            self._validate_openrouter()
        elif self.provider == "gemini":
            self._validate_gemini()
            # Initialize Native Gemini Client
            self.gemini_client = genai.Client(api_key=LLMSettings.GEMINI_API_KEY)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    def generate(self, prompt: str) -> str:
        """Main entry point for text generation."""
        if self.provider == "openrouter":
            return self._generate_openrouter(prompt)
        if self.provider == "gemini":
            return self._generate_gemini(prompt)
        raise RuntimeError("LLM provider misconfigured")

    # --- OpenRouter implementation ---
    def _validate_openrouter(self) -> None:
        if not LLMSettings.OPENROUTER_API_KEY:
            raise EnvironmentError("OPENROUTER_API_KEY not found in environment.")

    def _generate_openrouter(self, prompt: str) -> str:
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {LLMSettings.OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:3000", # Required by OpenRouter
            "X-Title": "ROOK AI-Brain"
        }
        
        data = {
            "model": LLMSettings.OPENROUTER_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": LLMSettings.TEMPERATURE,
            "max_tokens": LLMSettings.MAX_TOKENS
        }

        try:
            response = requests.post(url, headers=headers, data=json.dumps(data), timeout=30)
            response.raise_for_status()
            result = response.json()
            return result['choices'][0]['message']['content'].strip()
        except Exception as e:
            print(f"OpenRouter Error: {e}")
            raise RuntimeError(f"OpenRouter generation failed: {e}")

    # --- Gemini Native implementation ---
    def _validate_gemini(self) -> None:
        if not LLMSettings.GEMINI_API_KEY:
            raise EnvironmentError("GEMINI_API_KEY not found in environment.")

    def _generate_gemini(self, prompt: str) -> str:
        """
        Native Gemini 2.0 Flash implementation.
        """
        try:
            response = self.gemini_client.models.generate_content(
                model=LLMSettings.GEMINI_MODEL,
                contents=prompt
            )
            if not response.text:
                return "INSUFFICIENT EVIDENCE: Model returned empty response."
            return response.text.strip()
        except Exception as e:
            print(f"Gemini API Error: {e}")
            raise RuntimeError(f"Gemini generation failed: {e}")