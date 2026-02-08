import json
from typing import Dict, Any, List
from services.llm import LLMClient

class CompetitorAnalyzer:
    """
    Identifies direct and indirect competitors.
    Analyzes the "Competitive Gap" based on the brand's current positioning.
    """

    def __init__(self):
        self.llm = None

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self._build_prompt(context)

        try:
            if self.llm is None:
                self.llm = LLMClient()
            
            raw_output = self.llm.generate(prompt)
            parsed = self._parse_output(raw_output)
            source = "llm"
        except Exception as e:
            print(f"CompetitorAnalyzer Error: {e}")
            parsed = self._mock_competitors(context)
            source = "mock"

        return {
            "type": "competitor_analysis",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": "low",
        }

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
SYSTEM:
You are a competitive intelligence specialist. 

TASK:
Identify 3-4 likely competitors or market alternatives for this business.
Analyze how the subject brand differs (the "Rook Verdict").

USER:
Return ONLY a JSON object:
{{
  "competitors": [
    {{
      "name": str,
      "type": "direct" | "indirect",
      "advantage": str,
      "vulnerability": str
    }}
  ],
  "market_position": str,
  "rook_verdict": str
}}

Signals:
site_description: {context.get("site_description", "")}
services: {context.get("services", [])}
market_summary: {context.get("market_summary", "")}
"""

    def _parse_output(self, raw_output: str) -> Dict[str, Any]:
        try:
            clean_output = raw_output.strip().replace("```json", "").replace("```", "")
            return json.loads(clean_output)
        except Exception:
            return {"competitors": [], "market_position": "Unknown", "rook_verdict": "Insufficient data"}

    def _mock_competitors(self, context: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "competitors": [
                {
                    "name": "Generalist Agencies",
                    "type": "indirect",
                    "advantage": "Scale and broad service suite",
                    "vulnerability": "Lack of specialized outcome focus"
                },
                {
                    "name": "DIY/In-house",
                    "type": "indirect",
                    "advantage": "Zero direct cost",
                    "vulnerability": "High opportunity cost and lower quality"
                }
            ],
            "market_position": "Emerging Specialist",
            "rook_verdict": "The brand is competing on capability rather than unique outcome. To win, pivot to a specialized 'X for Y' promise."
        }