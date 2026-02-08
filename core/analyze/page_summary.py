from typing import Dict, Any, List
import json
from services.llm import LLMClient

class PageSummaryAnalyzer:
    """
    Analyzes specific pages from the crawled map.
    Identifies the intent, clarity, and conversion issues for each major URL.
    """
    def __init__(self):
        self.llm = None

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self._build_prompt(context)
        confidence = self._confidence_level(context)

        try:
            if self.llm is None:
                self.llm = LLMClient()
            raw_output = self.llm.generate(prompt)
            parsed = self._parse_output(raw_output)
            source = "llm"
        except Exception as e:
            print(f"PageSummary Error: {e}")
            parsed = self._mock_summaries(context)
            source = "mock"

        return {
            "type": "page_summary",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": confidence,
        }

    # -----------------------------
    # Prompt construction
    # -----------------------------

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
SYSTEM:
You are a senior marketing analyst. Analyze the following page map for intent and clarity.

TASK DEFINITION:
- Home: Diagnose if the promise is clear and outcome-oriented.
- About: Diagnose credibility and trust factors.
- Services: Diagnose offer scope and buyer fit.
- Blog/Other: Diagnose authority and insight depth.

SCORING RULES:
- If specificity is missing, clarity_score MUST be below 7.
- If proof or differentiation is weak, conversion_readiness MUST be "medium" or "low".
- issues MUST be explicitly listed for any score under 8.

USER:
Return ONLY a JSON object (no markdown):
{{
  "pages": [
    {{
      "page_type": str,
      "url": str,
      "summary": str,
      "clarity_score": float,
      "conversion_readiness": "low" | "medium" | "high",
      "issues": [str]
    }}
  ]
}}

Signals:
page_map: {context.get("page_map", {})}
value_proposition: {context.get("value_proposition", "")}
trust_signals: {context.get("trust_signals", [])}
cta_signals: {context.get("cta_signals", [])}
"""

    def _parse_output(self, raw_output: str) -> Dict[str, Any]:
        try:
            clean_output = raw_output.strip().replace("```json", "").replace("```", "")
            return json.loads(clean_output)
        except Exception:
            return {"pages": []}

    # -----------------------------
    # Mock fallback (Hackathon Safety)
    # -----------------------------

    def _mock_summaries(self, context: Dict[str, Any]) -> Dict[str, Any]:
        page_map = context.get("page_map", {}) or {}
        trust_signals = context.get("trust_signals", [])
        cta_signals = context.get("cta_signals", [])
        value_prop = context.get("value_proposition", "") or "the offering"

        pages: List[Dict[str, Any]] = []
        for page_type, page in page_map.items():
            if not isinstance(page, dict): continue
            
            # Simple heuristic scoring for the mock
            clarity = 6.5 if page.get("headings") else 4.0
            readiness = "high" if cta_signals else "low"
            
            pages.append({
                "page_type": page_type,
                "url": page.get("url", ""),
                "summary": f"{page_type.capitalize()} page focuses on {value_prop}.",
                "clarity_score": clarity,
                "conversion_readiness": readiness,
                "issues": ["Incomplete proof" if not trust_signals else "None observed"]
            })
        return {"pages": pages}

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        count = sum(1 for k in ["page_map", "trust_signals", "cta_signals"] if context.get(k))
        if count >= 3: return "high"
        if count == 2: return "medium"
        return "low"