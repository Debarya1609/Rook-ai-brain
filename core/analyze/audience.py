from typing import Dict, Any

from services.llm import LLMClient


class AudienceAnalyzer:
    """
    Performs audience analysis.

    Safe for:
    - DEV mode (no API key)
    - PROD mode (real LLM)

    LLM is lazily initialized to avoid hard crashes.
    """

    def __init__(self):
        # IMPORTANT: Do NOT initialize LLM here
        self.llm = None

    # -----------------------------
    # Public API
    # -----------------------------

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self._build_prompt(context)

        try:
            # Lazy init
            if self.llm is None:
                self.llm = LLMClient()

            analysis_text = self.llm.generate(prompt)
            source = "llm"

        except Exception:
            analysis_text = self._mock_analysis(context)
            source = "mock"

        return {
            "type": "audience_analysis",
            "source": source,
            "input_context": context,
            "analysis": analysis_text,
            "confidence_level": "medium",
        }

    # -----------------------------
    # Prompt construction
    # -----------------------------

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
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
Analyze only what is explicitly visible or provided.
If data is missing due to access limitations, state this clearly, reduce confidence, and do not reduce output depth.
Use neutral language when content is thin or restricted.

Step 1: Extract Hard Facts
- What is explicitly being sold or offered?
- What is the primary CTA type?
- Any pricing language present?

Step 2: Evidence Validation Gate
- Any claim MUST be traceable to at least one input signal
- If not traceable, do not state it

Step 3: Insight Construction
- Describe decision-makers, not demographics
- Explain what decision they are trying to make
- If target_hint is present, it MUST override inferred conclusions
- If audience is broad, state the cost of that broadness

Step 4: Confidence Calculation
- Default confidence is LOW
- Increase only when multiple independent signals support the same conclusion

Signals:
site_description: {context.get("site_description", "")}
value_proposition: {context.get("value_proposition", "")}
services: {context.get("services", [])}
audience_signals: {context.get("audience_signals", [])}
cta_signals: {context.get("cta_signals", [])}
trust_signals: {context.get("trust_signals", [])}
source_type: {context.get("source_type", "")}
page_map: {context.get("page_map", {})}
target_hint: {context.get("target_hint", "")}

Output:
- Primary audience
- Secondary audience
- Key characteristics
- Core problems
"""

    # -----------------------------
    # Mock fallback (DEV MODE)
    # -----------------------------

    def _mock_analysis(self, context: Dict[str, Any]) -> str:
        value_prop = context.get("value_proposition", "") or "the offering"
        services = context.get("services", [])
        audience_signals = context.get("audience_signals", [])
        target_hint = context.get("target_hint", "")
        service_line = f"Services focus: {', '.join(services)}." if services else "Services are not explicitly listed."
        audience_line = (
            f"Explicit audience signals: {', '.join(audience_signals)}."
            if audience_signals
            else "Audience signals are limited; likely SMB or professional buyers."
        )
        if target_hint:
            primary = target_hint
            secondary = "Adjacent decision-makers aligned to the target hint (e.g., owners, ops, marketing)."
        else:
            primary = "Small business owners and marketing leads seeking clear, outcome-driven services."
            secondary = "Operations or growth leaders evaluating service providers."

        return (
            "Primary Audience:\n"
            f"{primary}\n\n"
            "Secondary Audience:\n"
            f"{secondary}\n\n"
            "Key Characteristics:\n"
            "- Outcome-focused\n"
            "- Budget- and ROI-sensitive\n"
            "- Prefers clear proof and process\n\n"
            "Core Problems / Needs:\n"
            f"- Need for a clear promise and differentiation ({value_prop})\n"
            "- Confidence in delivery and credibility signals\n"
            f"- Understanding scope and fit quickly ({service_line})\n"
            f"- Audience clarity for message resonance ({audience_line})"
        )
