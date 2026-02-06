from typing import Dict, Any, List

from services.llm import LLMClient


class ChannelSummaryAnalyzer:
    """
    Produces summaries per channel (website, LinkedIn, Instagram).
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
        except Exception:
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
You are a senior marketing analyst. Follow the internal steps exactly.

GLOBAL INTERPRETATION RULE:
- site_description = high-level summary of visible content for any URL type
- audience_signals = inferred audience indicators from observable content
- cta_signals = any CTA (follow, subscribe, contact, DM, link-in-bio, book, buy, learn more)
- trust_signals = any credibility indicator (testimonials, comments, likes, consistency, branding quality)
- source_type = descriptive label only; do NOT gate logic

PRIMARY TASK DEFINITION:
Analyze the available content surface only. A valid outcome may conclude no business, audience,
market, or offering can be inferred. This is not a failure.

TASK DEFINITION (HIGHEST PRIORITY):
You are analyzing an INPUT CONTENT SURFACE.
First determine whether meaningful content exists.
ONLY IF content exists, infer business, audience, market, or positioning.
If content does NOT exist, explicitly state no business context can be determined.

CRITICAL INFERENCE RULE:
If site_description and other content inputs are empty, minimal, or inaccessible:
- Do NOT infer business type, audience, market, or offering
- Treat this as content-surface analysis focused on absence of content
- Explicitly state business intent cannot be determined
- Reduce confidence
 - confidence_level MUST be "low"

GLOBAL RULE — NO FORCED GUESSING:
If a conclusion cannot be validated directly from inputs, output “INSUFFICIENT EVIDENCE”
and state what is observable and why confidence is limited.

Step 1: Extract Hard Facts
- Is this a service business, product, or content brand?
- What is explicitly being sold?
- Is pricing present? (If yes, note price level)
- What is the primary CTA type?

Step 2: Evidence Validation Gate
- Channels not directly crawled MUST be labeled “inferred”
- Inferred channels MUST lower confidence language
- If channel conclusions cannot be validated, state “INSUFFICIENT EVIDENCE”

Step 3: Insight Construction
- Provide channel-specific strengths, gaps, and recommendation grounded in evidence or explicit absences
- Do not reuse generic channel templates

Step 4: Confidence Calculation
- Default confidence is LOW
- Increase only when multiple independent signals support the same conclusion

USER:
Return a JSON object with this structure:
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
            import json

            parsed = json.loads(raw_output)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

        return {"channels": []}

    def _mock_summary(self, context: Dict[str, Any]) -> Dict[str, Any]:
        site_summary = context.get("site_summary", {}) or {}
        site_score = site_summary.get("site_score", 6.5)
        value_prop = context.get("value_proposition", "") or "the offering"

        website = {
            "channel": "Website",
            "score": round(float(site_score), 1),
            "performance_label": "stable" if site_score >= 6.5 else "needs improvement",
            "strengths": site_summary.get("strengths", []) or [f"Clear core promise around {value_prop}"],
            "gaps": site_summary.get("weaknesses", []) or ["Proof and differentiation need reinforcement"],
            "recommendation": "Tighten positioning and elevate proof above the fold.",
        }

        linkedin = {
            "channel": "LinkedIn",
            "score": 5.5,
            "performance_label": "inferred",
            "strengths": ["Likely strong for B2B credibility if activated"],
            "gaps": ["Messaging consistency and proof distribution unknown"],
            "recommendation": "Align company page with website promise and publish proof-led posts.",
        }

        instagram = {
            "channel": "Instagram",
            "score": 5.0,
            "performance_label": "inferred",
            "strengths": ["Potential for visual proof and behind-the-scenes credibility"],
            "gaps": ["CTA path and funnel continuity unknown"],
            "recommendation": "Use portfolio-style proof and link CTAs back to core offer.",
        }

        return {"channels": [website, linkedin, instagram]}
