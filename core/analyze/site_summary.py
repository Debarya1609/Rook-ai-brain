from typing import Dict, Any, List

from services.llm import LLMClient


class SiteSummaryAnalyzer:
    """
    Synthesizes all page summaries into a site-wide verdict.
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
            "type": "site_summary",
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
- Any claim MUST be traceable to at least one input signal
- If not traceable, do not state it

Step 3: Insight Construction
- Synthesize strengths/weaknesses from page summaries only
- Narrative cohesion and conversion health must cite evidence or explicit absences

Step 4: Confidence Calculation
- Default confidence is LOW
- Increase only when multiple independent signals support the same conclusion

USER:
Return a JSON object with this structure:
{{
  "site_score": float,
  "strengths": [str],
  "weaknesses": [str],
  "narrative_cohesion": str,
  "conversion_health": str
}}

Inputs:
page_summaries: {context.get("page_summaries", [])}
value_proposition: {context.get("value_proposition", "")}
trust_signals: {context.get("trust_signals", [])}
cta_signals: {context.get("cta_signals", [])}
"""

    def _parse_output(self, raw_output: str) -> Dict[str, Any]:
        try:
            import json

            parsed = json.loads(raw_output)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

        return {
            "site_score": 0.0,
            "strengths": [],
            "weaknesses": [],
            "narrative_cohesion": "",
            "conversion_health": "",
        }

    def _mock_summary(self, context: Dict[str, Any]) -> Dict[str, Any]:
        page_summaries = context.get("page_summaries", []) or []
        trust_signals = context.get("trust_signals", [])
        cta_signals = context.get("cta_signals", [])
        value_prop = context.get("value_proposition", "") or "the offering"

        clarity_scores = [
            p.get("clarity_score", 0.0) for p in page_summaries if isinstance(p, dict)
        ]
        avg_score = sum(clarity_scores) / len(clarity_scores) if clarity_scores else 6.0

        strengths: List[str] = []
        weaknesses: List[str] = []

        if avg_score >= 7.0:
            strengths.append("Messaging clarity is consistent across key pages")
        else:
            weaknesses.append("Messaging clarity varies across pages")

        if trust_signals:
            strengths.append("Credibility cues are present")
        else:
            weaknesses.append("Credibility cues are limited")

        if cta_signals:
            strengths.append("CTAs are visible across the site")
        else:
            weaknesses.append("CTAs are inconsistent or weak")

        site_score = max(0.0, min(10.0, round(avg_score, 1)))

        return {
            "site_score": site_score,
            "strengths": strengths or [f"Core positioning around {value_prop} is present"],
            "weaknesses": weaknesses or ["Differentiation could be sharper"],
            "narrative_cohesion": (
                "Narrative flow is mostly coherent but would benefit from clearer sequencing."
            ),
            "conversion_health": (
                "Conversion readiness is moderate; strengthen proof and CTA clarity."
                if not cta_signals or not trust_signals
                else "Conversion readiness is solid across primary pages."
            ),
        }
