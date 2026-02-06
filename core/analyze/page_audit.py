from typing import Dict, Any, List

from services.llm import LLMClient


class PageAuditAnalyzer:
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
            parsed = self._mock_audit(context)
            source = "mock"

        return {
            "type": "page_audit",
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
You are a senior digital marketing consultant. Follow the internal steps exactly.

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

Step 3: Insight Construction
- Section-by-section critique (hero, services, narrative flow)
- Trust & CTA analysis grounded in evidence
- Marketing and strategic verdicts based only on validated signals
- If target_hint is present, it MUST override inferred conclusions

Step 4: Confidence Calculation
- Default confidence is LOW
- Increase only when multiple independent signals support the same conclusion

USER:
Return a JSON object (no markdown) with this exact structure:
{{
  "overview": str,
  "target_audience": str,
  "messaging_analysis": [
    {{
      "section": str,
      "verdict": str,
      "insight": str
    }}
  ],
  "trust_analysis": str,
  "cta_analysis": str,
  "marketing_verdict": str,
  "strategic_verdict": str,
  "score": {{
    "value": float,
    "reasoning": str
  }}
}}

Context:
site_description: {context.get("site_description", "")}
value_proposition: {context.get("value_proposition", "")}
services: {context.get("services", [])}
audience_signals: {context.get("audience_signals", [])}
trust_signals: {context.get("trust_signals", [])}
cta_signals: {context.get("cta_signals", [])}
page_map: {context.get("page_map", {})}
source_type: {context.get("source_type", "")}
source_url: {context.get("source_url", "")}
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
            "overview": raw_output,
            "target_audience": "",
            "messaging_analysis": [],
            "trust_analysis": "",
            "cta_analysis": "",
            "marketing_verdict": "",
            "strategic_verdict": "",
            "score": {
                "value": 0.0,
                "reasoning": "Unable to parse structured output.",
            },
        }

    def _mock_audit(self, context: Dict[str, Any]) -> Dict[str, Any]:
        site_description = context.get("site_description", "") or "the offering"
        value_prop = context.get("value_proposition", "") or "the core promise"
        services = context.get("services", [])
        audience_signals = context.get("audience_signals", [])
        trust_signals = context.get("trust_signals", [])
        cta_signals = context.get("cta_signals", [])
        page_map = context.get("page_map", {}) or {}
        target_hint = context.get("target_hint", "")

        hero_headings = self._headings_from_page_map(page_map, "home")
        services_headings = self._headings_from_page_map(page_map, "services")

        access_limited = not page_map

        messaging_sections: List[Dict[str, str]] = [
            {
                "section": "Hero / Positioning",
                "verdict": "Under-specific" if hero_headings else "Unclear",
                "insight": (
                    f"Hero messaging centers on {value_prop}. "
                    f"{'Key headings: ' + ', '.join(hero_headings) if hero_headings else 'Limited headline evidence.'}"
                ),
            },
            {
                "section": "Services / Offer Clarity",
                "verdict": "Partially articulated" if services else "Not explicit",
                "insight": (
                    f"Services appear as: {', '.join(services)}."
                    if services
                    else "Service offerings are not explicitly enumerated."
                ),
            },
            {
                "section": "Narrative Flow",
                "verdict": "Fragmented" if not trust_signals else "Moderate",
                "insight": (
                    "The narrative jumps from promise to CTA without enough proof or sequencing."
                    if not trust_signals
                    else "The story introduces proof but could sequence benefits more tightly."
                ),
            },
        ]

        target_line = (
            f"Targeting should explicitly align with: {target_hint}."
            if target_hint
            else "Audience targeting should be more specific based on current signals."
        )

        strengths = []
        weaknesses = []

        if value_prop:
            strengths.append("Clear value proposition foundation")
        if services:
            strengths.append("Services are visible")
        if trust_signals:
            strengths.append("Credibility cues are present")
        if cta_signals:
            strengths.append("CTAs are visible")

        if not trust_signals:
            weaknesses.append("Lack of proof assets reduces trust")
        if not audience_signals:
            weaknesses.append("Target audience is not explicit")
        if not services:
            weaknesses.append("Offer structure is unclear")
        if not cta_signals:
            weaknesses.append("CTA path is weak or inconsistent")
        if access_limited:
            weaknesses.append("Limited accessible content constrains conclusions")

        score_value = 6.6
        if not trust_signals:
            score_value -= 0.7
        if not audience_signals:
            score_value -= 0.5
        if not services:
            score_value -= 0.4
        if cta_signals:
            score_value += 0.2
        if access_limited:
            score_value -= 0.6
        score_value = max(0.0, min(10.0, round(score_value, 1)))

        return {
            "overview": (
                f"The surface presents {site_description}. Positioning is understandable "
                "but differentiation and proof are not yet decisive."
                + (" Access is limited to publicly visible content." if access_limited else "")
            ),
            "target_audience": (
                f"Audience cues include: {', '.join(audience_signals) if audience_signals else 'no explicit cues'}. "
                f"{target_line}"
            ),
            "messaging_analysis": messaging_sections,
            "trust_analysis": (
                "Trust signals are limited; add testimonials, logos, or case studies to reduce perceived risk."
                if not trust_signals
                else f"Trust signals detected: {', '.join(trust_signals)}. Elevate them above the fold."
            ),
            "cta_analysis": (
                "CTAs are present but can be strengthened with clearer outcomes."
                if cta_signals
                else "CTA presence is weak; add direct next-step actions and reduce friction."
            ),
            "marketing_verdict": (
                f"Strengths: {', '.join(strengths) if strengths else 'Limited'}. "
                f"Weaknesses: {', '.join(weaknesses) if weaknesses else 'None observed'}."
            ),
            "strategic_verdict": (
                "Positioning is viable but needs sharper differentiation and proof to scale demand."
                if not trust_signals
                else "Positioning is sound; strengthen proof and CTA sequencing to improve conversion."
            ),
            "score": {
                "value": score_value,
                "reasoning": (
                    "Score reflects clarity, audience specificity, proof density, and conversion readiness "
                    "based on accessible signals."
                ),
            },
        }

    def _headings_from_page_map(self, page_map: Dict[str, Any], page_type: str) -> List[str]:
        page = page_map.get(page_type, {}) if isinstance(page_map, dict) else {}
        headings = (page.get("headings", {}) or {}) if isinstance(page, dict) else {}
        h1 = headings.get("h1", []) if isinstance(headings, dict) else []
        h2 = headings.get("h2", []) if isinstance(headings, dict) else []
        return [h for h in (h1 + h2) if isinstance(h, str)]

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        signals = 0
        if context.get("page_map"):
            signals += 1
        if context.get("trust_signals"):
            signals += 1
        if context.get("cta_signals"):
            signals += 1
        if context.get("audience_signals"):
            signals += 1
        if signals >= 4:
            return "high"
        if signals >= 2:
            return "medium"
        return "low"
