from typing import Dict, Any, List
import json
from services.llm import LLMClient

class PageAuditAnalyzer:
    """
    Performs a section-by-section marketing audit of the input content surface.
    
    Output is strictly structured JSON to drive the React dashboard UI.
    """
    def __init__(self):
        self.llm = None

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self._build_prompt(context)
        confidence = self._confidence_level(context)

        try:
            if self.llm is None:
                self.llm = LLMClient()
            
            # Requesting JSON output from the LLM
            raw_output = self.llm.generate(prompt)
            parsed = self._parse_output(raw_output)
            source = "llm"
        except Exception as e:
            print(f"PageAudit Error: {e}")
            parsed = self._mock_audit(context)
            source = "mock"

        return {
            "type": "page_audit",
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
You are a senior digital marketing consultant. Follow the internal steps exactly.

GLOBAL INTERPRETATION RULE:
- site_description: visible content summary
- audience_signals: inferred indicators
- cta_signals: conversion indicators (buttons, links, DMs)
- trust_signals: credibility markers (testimonials, logos, proof)

PRIMARY TASK DEFINITION:
Analyze the available content surface. Determine if meaningful content exists.
If not, state that no business context can be determined and set confidence to "low".

Step 1: Extract Hard Facts (Sold items, CTA types, Pricing)
Step 2: Evidence Validation (No claims without signal traceability)
Step 3: Insight Construction (Critique hero, services, and narrative flow)
Step 4: Score Calculation (0.0 - 10.0 based on conversion readiness)

USER:
Return a JSON object (no markdown) with this exact structure:
{{
  "overview": str,
  "target_audience": str,
  "messaging_analysis": [
    {{ "section": str, "verdict": str, "insight": str }}
  ],
  "trust_analysis": str,
  "cta_analysis": str,
  "marketing_verdict": str,
  "strategic_verdict": str,
  "score": {{ "value": float, "reasoning": str }}
}}

Signals:
site_description: {context.get("site_description", "")}
value_proposition: {context.get("value_proposition", "")}
services: {context.get("services", [])}
audience_signals: {context.get("audience_signals", [])}
trust_signals: {context.get("trust_signals", [])}
cta_signals: {context.get("cta_signals", [])}
page_map: {context.get("page_map", {})}
{target_hint_text}
"""

    def _parse_output(self, raw_output: str) -> Dict[str, Any]:
        """Safely converts LLM string to JSON."""
        try:
            # Handle potential markdown code block wrapping
            clean_output = raw_output.strip().replace("```json", "").replace("```", "")
            return json.loads(clean_output)
        except Exception:
            # Fallback structure if parsing fails
            return {
                "overview": raw_output,
                "score": {"value": 0.0, "reasoning": "JSON parse error"}
            }

    # -----------------------------
    # Mock fallback (Hackathon Safe-Mode)
    # -----------------------------

    def _mock_audit(self, context: Dict[str, Any]) -> Dict[str, Any]:
        # ... (Uses your logic to build a structured mock response)
        # This ensures the React Grid always gets the expected keys
        return {
            "overview": "Mock audit generated due to connectivity issues.",
            "messaging_analysis": [{"section": "Hero", "verdict": "Unverified", "insight": "Mocking..."}],
            "score": {"value": 5.0, "reasoning": "Mock fallback"}
        }

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        signals = sum(1 for k in ["page_map", "trust_signals", "cta_signals", "audience_signals"] if context.get(k))
        if signals >= 4: return "high"
        if signals >= 2: return "medium"
        return "low"