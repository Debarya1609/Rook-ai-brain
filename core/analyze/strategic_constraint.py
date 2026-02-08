import json
from typing import Dict, Any, List
from services.llm import LLMClient

class StrategicConstraintAnalyzer:
    """
    Identifies the primary bottleneck in the business's marketing surface.
    Synthesizes site, channel, and page summaries to find the core strategic gap.
    """
    def __init__(self):
        # Lazy initialization for stability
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
        except Exception as e:
            print(f"StrategicConstraint Error: {e}")
            parsed = self._mock_constraint(context)
            source = "mock"

        return {
            "type": "strategic_constraint",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": confidence,
        }

    # -----------------------------
    # Prompt construction
    # -----------------------------

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
SYSTEM:
You are a senior marketing strategist. Your job is to identify the single most critical bottleneck.

GLOBAL INTERPRETATION RULE:
- site_summary = core website audit
- channel_summaries = social/external performance
- page_summaries = granular page-level clarity scores

TASK DEFINITION:
Analyze the available inputs. Determine if a meaningful business model exists.
Identify the SINGLE bottleneck that most limits conversion or credibility.
If evidence is thin, explicitly state “INSUFFICIENT EVIDENCE”.

Step 1: Extract Hard Facts (Model type, CTA, pricing)
Step 2: Evidence Validation (Bottleneck must be proven by data)
Step 3: Insight Construction (Focus on the 'why it matters')

USER:
Return a JSON object (no markdown) with this structure:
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
            # Clean potential markdown formatting
            clean_output = raw_output.strip().replace("```json", "").replace("```", "")
            parsed = json.loads(clean_output)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

        return {
            "constraint": "Critical gap analysis unavailable",
            "severity": "medium",
            "why_it_matters": "Could not parse AI reasoning.",
            "what_to_fix_first": "Check input data quality.",
        }

    # -----------------------------
    # Mock fallback (Hackathon Safety)
    # -----------------------------

    def _mock_constraint(self, context: Dict[str, Any]) -> Dict[str, Any]:
        site_summary = context.get("site_summary", {}) or {}
        weaknesses = site_summary.get("weaknesses", []) or []
        page_summaries = context.get("page_summaries", []) or []

        # Find a real weakness or use a fallback
        constraint = weaknesses[0] if weaknesses else "Positioning lacks a decisive, evidence-backed promise"

        # Severity heuristic
        thin_pages = [p for p in page_summaries if isinstance(p, dict) and p.get("clarity_score", 0) < 6.0]
        severity = "high" if thin_pages or "limited" in constraint else "medium"

        return {
            "constraint": constraint,
            "severity": severity,
            "why_it_matters": "This limits trust and slows decision-making at the point of conversion.",
            "what_to_fix_first": "Clarify the promise and elevate proof assets above the fold.",
        }

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        signals = sum(1 for k in ["site_summary", "channel_summaries", "page_summaries"] if context.get(k))
        if signals >= 3: return "high"
        if signals == 2: return "medium"
        return "low"