import json
from typing import Dict, Any, List
from services.llm import LLMClient

class ChannelSummaryAnalyzer:
    """
    Evaluates brand presence across digital channels.
    Synthesizes website data and infers performance for social platforms.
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
            print(f"ChannelSummary Error: {e}")
            parsed = self._mock_summary(context)
            source = "mock"

        return {
            "type": "channel_summary",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": "medium",
        }

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
SYSTEM:
You are a senior multi-channel marketing strategist. 
Analyze the brand's presence across Website, LinkedIn, and Instagram.

TASK:
1. Website: Use the provided site_summary to grade performance.
2. Social: If not directly crawled, label as "inferred" and provide strategic gaps.
3. If data is thin, explicitly state "INSUFFICIENT EVIDENCE".

USER:
Return ONLY a JSON object:
{{
  "channels": [
    {{
      "channel": str,
      "score": float,
      "performance_label": str,
      "strengths": [str],
      "gaps": [str],
      "recommendation": str
    }}
  ]
}}

Inputs:
site_summary: {context.get("site_summary", {})}
value_proposition: {context.get("value_proposition", "")}
audience_signals: {context.get("audience_signals", [])}
"""

    def _parse_output(self, raw_output: str) -> Dict[str, Any]:
        try:
            clean_output = raw_output.strip().replace("```json", "").replace("```", "")
            return json.loads(clean_output)
        except Exception:
            return {"channels": []}

    def _mock_summary(self, context: Dict[str, Any]) -> Dict[str, Any]:
        site_score = context.get("site_summary", {}).get("site_score", 6.5)
        return {
            "channels": [
                {
                    "channel": "Website",
                    "score": site_score,
                    "performance_label": "stable",
                    "strengths": ["Clear core promise"],
                    "gaps": ["Proof density could be higher"],
                    "recommendation": "Elevate proof above the fold."
                },
                {
                    "channel": "LinkedIn",
                    "score": 5.5,
                    "performance_label": "inferred",
                    "strengths": ["B2B authority potential"],
                    "gaps": ["Consistency with web promise unknown"],
                    "recommendation": "Align company page headline with website."
                }
            ]
        }