from typing import Dict, Any
from services.llm import LLMClient

class MarketAnalyzer:
    """
    Performs deep market and competitive analysis.
    
    Features:
    - Lazy LLM initialization for stability.
    - Tiered confidence levels based on signal density.
    - Content-surface safety gates to prevent hallucinated niches.
    """

    def __init__(self):
        # Lazy initialization to prevent startup crashes
        self.llm = None

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self._build_prompt(context)
        confidence = self._confidence_level(context)

        try:
            # Initialize client only when needed
            if self.llm is None:
                self.llm = LLMClient()

            analysis_text = self.llm.generate(prompt)
            source = "llm"
        except Exception as e:
            # Fallback to local reasoning if API or network fails
            print(f"MarketAnalyzer Error: {e}")
            analysis_text = self._mock_analysis(context)
            source = "mock"

        return {
            "type": "market_analysis",
            "source": source,
            "input_context": context,
            "analysis": analysis_text,
            "confidence_level": confidence,
        }

    # -----------------------------
    # Prompt construction
    # -----------------------------

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
You are a senior market strategist and competitive intelligence expert. 

GLOBAL INTERPRETATION RULE:
- site_description: visible content summary
- audience_signals: inferred indicators
- cta_signals: observed conversion points
- trust_signals: credibility markers

TASK DEFINITION:
Analyze the provided signals to define the competitive landscape. 
If input content is empty or inaccessible, you MUST state that no market intent can be determined.

CRITICAL INFERENCE RULE:
- No meaningful content = NO forced guessing.
- If data is missing, explicitly state access limitations.
- Reduce confidence to "low" if signals are sparse.

Step 1: Extract Hard Facts
- What is being sold? (Products/Services)
- Primary CTA type (Direct Buy vs. Lead Gen)
- Visible pricing or packaging language?

Step 2: Market Inference Gate
- Only define segments if explicitly supported by services + CTA language.
- Never invent academic or freemium use cases if not visible.

Step 3: Strategic Output
- Provide a summary of the market category.
- Identify likely customer segments.
- Define the competitive landscape (Direct vs. Indirect).
- Locate differentiation opportunities.

Signals:
site_description: {context.get("site_description", "")}
value_proposition: {context.get("value_proposition", "")}
services: {context.get("services", [])}
audience_signals: {context.get("audience_signals", [])}
page_map: {context.get("page_map", {})}
cta_signals: {context.get("cta_signals", [])}
trust_signals: {context.get("trust_signals", [])}
source_type: {context.get("source_type", "")}

Output Format:
### Market Summary
### Customer Segments
### Competitive Landscape
### Differentiation Opportunities
### Go-to-Market Considerations
"""

    # -----------------------------
    # Mock fallback (HACKATHON SAFE-MODE)
    # -----------------------------

    def _mock_analysis(self, context: Dict[str, Any]) -> str:
        site_desc = context.get("site_description", "") or "the offering"
        services = context.get("services", [])
        access_limited = not context.get("page_map")

        services_text = f"focusing on {', '.join(services)}" if services else "with unlisted specifics"

        return (
            "### Market Summary\n"
            f"The market consists of entities seeking solutions for {site_desc}. The provider operates in a service-oriented niche {services_text}.\n\n"
            "### Customer Segments\n"
            "- Professional service buyers\n"
            "- B2B decision makers looking for specific outcomes\n\n"
            "### Competitive Landscape\n"
            "- Direct: Similar specialized agencies\n"
            "- Indirect: Generalist consultants and in-house teams\n\n"
            "### Differentiation Opportunities\n"
            "- Highlight unique delivery speed or proprietary methodology\n"
            "- Leverage trust signals more aggressively in the header\n\n"
            "### Go-to-Market Considerations\n"
            "- Narrow down the primary CTA to reduce friction\n"
            f"- Access Status: {'Restricted data view' if access_limited else 'Standard data view'}"
        )

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        """Heuristic to determine how much the AI actually knows."""
        signals = 0
        if context.get("services"): signals += 1
        if context.get("audience_signals"): signals += 1
        if context.get("page_map"): signals += 1
        if context.get("trust_signals") or context.get("cta_signals"): signals += 1
        
        if signals >= 4: return "high"
        if signals >= 2: return "medium"
        return "low"