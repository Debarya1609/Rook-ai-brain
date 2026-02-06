from typing import Dict, Any

from services.llm import LLMClient


class StrategicConstraintAnalyzer:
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
        except Exception:
            parsed = self._mock_constraint(context)
            source = "mock"

        return {
            "type": "strategic_constraint",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": confidence,
        }

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
SYSTEM:
You are a senior marketing strategist. Follow the internal steps exactly.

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
- If constraint cannot be proven, say “INSUFFICIENT EVIDENCE”

Step 3: Insight Construction
- Choose the single bottleneck that most limits conversion or credibility
- Ground only in observed summaries and explicit absences

Step 4: Confidence Calculation
- Default confidence is LOW
- Increase only when multiple independent signals support the same conclusion

USER:
Return a JSON object with this structure:
{{
  "constraint": str,
  "severity": "low" | "medium" | "high",
  "why_it_matters": str,
  "what_to_fix_first": str
}}

Inputs:
site_summary: {context.get("site_summary", {})}
channel_summaries: {context.get("channel_summaries", [])}
page_summaries: {context.get("page_summaries", [])}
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
            "constraint": raw_output,
            "severity": "medium",
            "why_it_matters": "",
            "what_to_fix_first": "",
        }

    def _mock_constraint(self, context: Dict[str, Any]) -> Dict[str, Any]:
        site_summary = context.get("site_summary", {}) or {}
        weaknesses = site_summary.get("weaknesses", []) or []
        page_summaries = context.get("page_summaries", []) or []

        if weaknesses:
            constraint = weaknesses[0]
        else:
            constraint = "Positioning lacks a decisive, evidence-backed promise"

        thin_pages = [
            p for p in page_summaries if isinstance(p, dict) and p.get("clarity_score", 0) < 6.0
        ]
        severity = "high" if thin_pages or "limited" in constraint or "not" in constraint else "medium"

        return {
            "constraint": constraint,
            "severity": severity,
            "why_it_matters": "This limits trust and slows decision-making at the point of conversion.",
            "what_to_fix_first": "Clarify the promise and elevate proof assets above the fold.",
        }

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        signals = 0
        if context.get("site_summary"):
            signals += 1
        if context.get("channel_summaries"):
            signals += 1
        if context.get("page_summaries"):
            signals += 1
        if signals >= 3:
            return "high"
        if signals == 2:
            return "medium"
        return "low"
