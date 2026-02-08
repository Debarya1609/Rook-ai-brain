import json
from typing import Dict, Any, List
from services.llm import LLMClient

class PositioningAnalyzer:
    """
    Evaluates the brand's core promise, narrative consistency, and differentiation.
    Uses structural signals from the page map to identify voice and tone.
    """
    def __init__(self):
        # Lazy initialization to prevent startup overhead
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
            print(f"PositioningAnalyzer Error: {e}")
            parsed = self._mock_analysis(context)
            source = "mock"

        return {
            "type": "positioning_analysis",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": confidence,
        }

    # -----------------------------
    # Prompt construction
    # -----------------------------

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        target_hint = context.get("target_hint", "")
        target_hint_text = f"Target hint: {target_hint}" if target_hint else "Target hint: (none)"

        return f"""
SYSTEM:
You are a senior brand strategist. Your task is to critique the brand's market positioning.

GLOBAL INTERPRETATION RULE:
- site_description: visible content summary.
- value_proposition: the primary benefit claimed.
- differentiation: how they stand out from alternatives.

Step 1: Extract Hard Facts (Sold items, CTA, price indicators)
Step 2: Positioning Rules (Claimed vs. Proven positioning)
Step 3: Narrative Audit (Does the story flow or is it fragmented?)
Step 4: Target Hint Integration (If present, it MUST override inferred conclusions)

USER:
Return ONLY a JSON object (no markdown) with this structure:
{{
  "brand_promise": str,
  "differentiation": str,
  "narrative_consistency": str,
  "voice_and_tone": str,
  "positioning_verdict": str
}}

Signals:
site_description: {context.get("site_description", "")}
value_proposition: {context.get("value_proposition", "")}
services: {context.get("services", [])}
page_map: {context.get("page_map", {})}
audience_signals: {context.get("audience_signals", [])}
{target_hint_text}
"""

    def _parse_output(self, raw_output: str) -> Dict[str, Any]:
        try:
            clean_output = raw_output.strip().replace("```json", "").replace("```", "")
            return json.loads(clean_output)
        except Exception:
            return {
                "brand_promise": raw_output,
                "differentiation": "Parsing error.",
                "narrative_consistency": "",
                "voice_and_tone": "",
                "positioning_verdict": "Check input data format."
            }

    # -----------------------------
    # Mock fallback (Hackathon Safety)
    # -----------------------------

    def _mock_analysis(self, context: Dict[str, Any]) -> Dict[str, Any]:
        value_prop = context.get("value_proposition", "") or "the core offering"
        target_hint = context.get("target_hint", "")
        page_map = context.get("page_map", {}) or {}

        home_headings = self._headings_from_page_map(page_map, "home")
        
        return {
            "brand_promise": f"The promise centers on {value_prop}, but lacks specific outcome framing.",
            "differentiation": f"Weak differentiation detected in headings: {', '.join(home_headings[:2]) if home_headings else 'Generic'}.",
            "narrative_consistency": "Moderately consistent, but transitions lack a strong strategic arc.",
            "voice_and_tone": "Professional and steady, but lacks a unique brand personality.",
            "positioning_verdict": f"Viable foundation. {'Aligning to: ' + target_hint if target_hint else 'Needs sharper audience focus.'}"
        }

    def _headings_from_page_map(self, page_map: Dict[str, Any], page_type: str) -> List[str]:
        page = page_map.get(page_type, {}) if isinstance(page_map, dict) else {}
        headings = (page.get("headings", {}) or {}) if isinstance(page, dict) else {}
        h1 = headings.get("h1", []) if isinstance(headings, dict) else []
        return [h for h in h1 if isinstance(h, str)]

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        signals = sum(1 for k in ["value_proposition", "page_map", "audience_signals", "services"] if context.get(k))
        if signals >= 4: return "high"
        if signals >= 2: return "medium"
        return "low"