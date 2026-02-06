from typing import Dict, Any

from services.llm import LLMClient


class MarketAnalyzer:
    """
    Performs market analysis.

    Safe for:
    - DEV mode (no API key)
    - PROD mode (real LLM)

    LLM is lazily initialized to avoid hard crashes.
    """

    def __init__(self):
        self.llm = None

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self._build_prompt(context)
        confidence = self._confidence_level(context)

        try:
            if self.llm is None:
                self.llm = LLMClient()

            analysis_text = self.llm.generate(prompt)
            source = "llm"
        except Exception:
            analysis_text = self._mock_analysis(context)
            source = "mock"

        return {
            "type": "market_analysis",
            "source": source,
            "input_context": context,
            "analysis": analysis_text,
            "confidence_level": confidence,
        }

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
You are a senior market strategist. Follow the internal steps exactly.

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
- Do NOT infer business type, market, or offering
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

Step 2: Market Inference Gate (MANDATORY)
- Market inference is ONLY allowed if a buyer type is explicitly indicated by services + CTA language
- If services indicate an agency or consultancy AND no buyer role is explicitly named:
  output: “The available inputs indicate a service-based agency, but do not provide sufficient evidence
  to confidently define a specific buyer segment.”
- NEVER invent students, academic use cases, productivity apps, or freemium GTM

Step 3: Evidence Lock
- Any claim MUST be traceable to at least one input signal
- If not traceable, do not state it

Step 4: Confidence Derivation
- Default confidence is LOW
- Increase only when multiple independent signals support the same conclusion

Signals:
site_description: {context.get("site_description", "")}
value_proposition: {context.get("value_proposition", "")}
services: {context.get("services", [])}
audience_signals: {context.get("audience_signals", [])}
page_map: {context.get("page_map", {})}
cta_signals: {context.get("cta_signals", [])}
trust_signals: {context.get("trust_signals", [])}
source_type: {context.get("source_type", "")}

Output:
- Market summary
- Customer segments
- Competitive landscape
- Differentiation opportunities
- Go-to-market considerations
- Access limitations (if any)
"""

    def _mock_analysis(self, context: Dict[str, Any]) -> str:
        site_description = context.get("site_description", "") or "the offering"
        services = context.get("services", [])
        audience_signals = context.get("audience_signals", [])
        trust_signals = context.get("trust_signals", [])
        access_limited = not context.get("page_map")

        segments = (
            ", ".join(audience_signals)
            if audience_signals
            else "SMB owners, marketing leads, and operational decision-makers"
        )
        services_line = f"Core services: {', '.join(services)}." if services else "Core services are not explicit."

        return (
            "Market Summary:\n"
            f"The market revolves around buyers seeking {site_description}. {services_line}\n\n"
            "Customer Segments:\n"
            f"- {segments}\n\n"
            "Competitive Landscape:\n"
            "- Service providers with similar positioning claims\n"
            "- DIY or in-house alternatives\n\n"
            "Differentiation Opportunities:\n"
            "- Clarify a specific outcome and audience fit\n"
            "- Increase proof density (case studies, logos)\n\n"
            "Go-to-Market Considerations:\n"
            "- Tighten positioning for faster qualification\n"
            "- Emphasize proof-led CTAs and clear next steps\n\n"
            f"Access Limitations:\n- {'Limited public content' if access_limited else 'None observed'}"
        )

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        signals = 0
        if context.get("services"):
            signals += 1
        if context.get("audience_signals"):
            signals += 1
        if context.get("page_map"):
            signals += 1
        if context.get("trust_signals") or context.get("cta_signals"):
            signals += 1
        if signals >= 4:
            return "high"
        if signals >= 2:
            return "medium"
        return "low"
