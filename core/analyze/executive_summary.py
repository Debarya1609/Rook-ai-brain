from typing import Dict, Any, List

from services.llm import LLMClient


class ExecutiveSummaryAnalyzer:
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
            parsed = self._mock_summary(context)
            source = "mock"

        return {
            "type": "executive_summary",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": confidence,
        }

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
SYSTEM:
You are a senior marketing executive. Follow the internal steps exactly.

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
- Executive summary must synthesize ONLY validated findings; no new claims

Step 3: Insight Construction
- Synthesize only validated findings from site/channel summaries and the strategic constraint
- If upstream analyzers show uncertainty, preserve it explicitly

Step 4: Confidence Calculation
- Default confidence is LOW
- Increase only when multiple independent signals support the same conclusion

USER:
Return a JSON object with this structure:
{{
  "overall_score": float,
  "summary": str,
  "key_wins": [str],
  "primary_blocker": str,
  "next_best_action": str
}}

Inputs:
site_summary: {context.get("site_summary", {})}
channel_summaries: {context.get("channel_summaries", [])}
strategic_constraint: {context.get("strategic_constraint", {})}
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
            "overall_score": 0.0,
            "summary": raw_output,
            "key_wins": [],
            "primary_blocker": "",
            "next_best_action": "",
        }

    def _mock_summary(self, context: Dict[str, Any]) -> Dict[str, Any]:
        site_summary = context.get("site_summary", {}) or {}
        channel_summaries = context.get("channel_summaries", []) or []
        constraint = context.get("strategic_constraint", {}) or {}

        site_score = float(site_summary.get("site_score", 6.0))
        channel_scores = [
            c.get("score", 0.0) for c in channel_summaries if isinstance(c, dict)
        ]
        if channel_scores:
            overall_score = (site_score + sum(channel_scores) / len(channel_scores)) / 2
        else:
            overall_score = site_score
        overall_score = max(0.0, min(10.0, round(overall_score, 1)))

        strengths = site_summary.get("strengths", []) or []
        key_wins: List[str] = strengths[:3] if strengths else ["Core promise is present"]

        primary_blocker = constraint.get("constraint") or "Positioning clarity is not yet sharp enough"
        next_action = constraint.get("what_to_fix_first") or "Sharpen positioning and elevate proof above the fold."

        access_note = ""
        if not site_summary:
            access_note = " Analysis is constrained by limited accessible content."

        return {
            "overall_score": overall_score,
            "summary": "The business has a credible foundation but requires sharper positioning and stronger proof."
            + access_note,
            "key_wins": key_wins,
            "primary_blocker": primary_blocker,
            "next_best_action": next_action,
        }

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        signals = 0
        if context.get("site_summary"):
            signals += 1
        if context.get("channel_summaries"):
            signals += 1
        if context.get("strategic_constraint"):
            signals += 1
        if signals >= 3:
            return "high"
        if signals == 2:
            return "medium"
        return "low"
