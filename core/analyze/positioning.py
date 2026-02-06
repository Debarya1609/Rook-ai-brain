from typing import Dict, Any, List

from services.llm import LLMClient


class PositioningAnalyzer:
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
            parsed = self._mock_analysis(context)
            source = "mock"

        return {
            "type": "positioning_analysis",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": confidence,
        }

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        target_hint = context.get("target_hint", "")
        target_hint_text = f"Target hint: {target_hint}" if target_hint else "Target hint: (none)"

        return f"""
SYSTEM:
You are a senior brand strategist. Follow the internal steps exactly.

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
Analyze only what is explicitly visible or provided.
If data is missing due to access limitations, state this clearly, reduce confidence, and do not reduce output depth.
Use neutral language when content is thin or restricted.

Step 1: Extract Hard Facts
- What is explicitly being sold?
- What is the primary CTA type?
- Any pricing language present?

Step 2: Evidence Validation Gate
- Any claim MUST be traceable to at least one input signal
- If not traceable, do not state it

Step 3: Positioning Rules
- Separate claimed positioning vs proven positioning
- If differentiation is weak, explain exactly why using evidence
- If target_hint is present, it MUST override inferred conclusions

Step 4: Confidence Calculation
- Default confidence is LOW
- Increase only when multiple independent signals support the same conclusion

USER:
Return a JSON object (no markdown) with this exact structure:
{{
  "brand_promise": str,
  "differentiation": str,
  "narrative_consistency": str,
  "voice_and_tone": str,
  "positioning_verdict": str
}}

Use page_map headings and value_proposition heavily.

Context:
site_description: {context.get("site_description", "")}
value_proposition: {context.get("value_proposition", "")}
services: {context.get("services", [])}
page_map: {context.get("page_map", {})}
audience_signals: {context.get("audience_signals", [])}
{target_hint_text}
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
            "brand_promise": raw_output,
            "differentiation": "",
            "narrative_consistency": "",
            "voice_and_tone": "",
            "positioning_verdict": "",
        }

    def _mock_analysis(self, context: Dict[str, Any]) -> Dict[str, Any]:
        value_prop = context.get("value_proposition", "") or "the core promise"
        audience_signals = context.get("audience_signals", [])
        services = context.get("services", [])
        page_map = context.get("page_map", {}) or {}
        target_hint = context.get("target_hint", "")
        access_limited = not page_map

        home_headings = self._headings_from_page_map(page_map, "home")
        services_headings = self._headings_from_page_map(page_map, "services")

        target_line = (
            f"Positioning should explicitly align with: {target_hint}."
            if target_hint
            else "Target audience specificity is limited based on current signals."
        )

        return {
            "brand_promise": (
                f"The brand promise centers on {value_prop}, but the outcome is not yet framed with enough "
                "specificity to be memorable."
                + (" Access is limited to publicly visible content." if access_limited else "")
            ),
            "differentiation": (
                "Differentiation appears weak; headlines emphasize capability over unique advantage. "
                f"{'Key headings: ' + ', '.join(home_headings) if home_headings else 'Limited headline evidence.'}"
            ),
            "narrative_consistency": (
                "Narrative is moderately consistent, but transitions between promise and offer lack a clear arc. "
                f"{'Services framing: ' + ', '.join(services_headings) if services_headings else 'Services framing is thin.'}"
            ),
            "voice_and_tone": (
                "Voice is professional and service-oriented, but it does not signal a distinctive personality."
            ),
            "positioning_verdict": (
                "Positioning is credible but not sharp. Clarify the specific audience and unique outcome to stand out. "
                f"{target_line} Audience cues: {', '.join(audience_signals) if audience_signals else 'none detected'}. "
                f"Services: {', '.join(services) if services else 'not clearly listed'}."
            ),
        }

    def _headings_from_page_map(self, page_map: Dict[str, Any], page_type: str) -> List[str]:
        page = page_map.get(page_type, {}) if isinstance(page_map, dict) else {}
        headings = (page.get("headings", {}) or {}) if isinstance(page, dict) else {}
        h1 = headings.get("h1", []) if isinstance(headings, dict) else []
        h2 = headings.get("h2", []) if isinstance(headings, dict) else []
        return [h for h in (h1 + h2) if isinstance(h, str)]

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        signals = 0
        if context.get("value_proposition"):
            signals += 1
        if context.get("page_map"):
            signals += 1
        if context.get("audience_signals"):
            signals += 1
        if context.get("services"):
            signals += 1
        if signals >= 4:
            return "high"
        if signals >= 2:
            return "medium"
        return "low"
