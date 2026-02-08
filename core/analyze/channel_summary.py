import json
from typing import Dict, Any, List
from services.llm import LLMClient

class ChannelSummaryAnalyzer:
    """
    Evaluates brand presence across different digital channels.
    Synthesizes specific website data and infers performance for social platforms.
    """

    def __init__(self):
        # Lazy initialization for stability
        self.llm = None

    def analyze(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self._build_prompt(context)

        try:
            if self.llm is None:
                self.llm = LLMClient()

            raw_output = self.llm.generate(prompt)
            parsed = self._parse_output(raw_output)
            source = "llm"
        except Exception as e:
            print(f"ChannelSummary Error: {e}")
            parsed = self._mock_summary(context)
            source = "mock"

        return {
            "type": "channel_summary",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": "medium",
        }

    # -----------------------------
    # Prompt construction
    # -----------------------------

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
SYSTEM:
You are a senior marketing analyst. Analyze the brand's multi-channel presence.

TASK DEFINITION:
- Website: Use the provided site_summary to grade performance.
- Social (LinkedIn/IG): If not directly crawled, label as "inferred" and provide strategic gaps.
- If content is missing for any channel, state "INSUFFICIENT EVIDENCE".

USER:
Return ONLY a JSON object (no markdown):
{{
  "channels": [
    {{
      "channel": str,
      "score": float,
      "performance_label": str,
      "strengths": [str],
      "gaps": [str],
      "recommendation": str
    }}
  ]
}}

Inputs:
site_summary: {context.get("site_summary", {})}
value_proposition: {context.get("value_proposition", "")}
audience_signals: {context.get("audience_signals", [])}
"""

    def _parse_output(self, raw_output: str) -> Dict[str, Any]:
        try:
            clean_output = raw_output.strip().replace("```json", "").replace("```", "")
            return json.loads(clean_output)
        except Exception:
            return {"channels": []}

    # -----------------------------
    # Mock fallback (Hackathon Safety)
    # -----------------------------

    def _mock_summary(self, context: Dict[str, Any]) -> Dict[str, Any]:
        site_summary = context.get("site_summary", {}) or {}
        site_score = site_summary.get("site_score", 6.5)
        value_prop = context.get("value_proposition", "") or "the offering"

        # 1. Website Channel (Data-backed)
        website = {
            "channel": "Website",
            "score": round(float(site_score), 1),
            "performance_label": "stable" if site_score >= 6.5 else "needs improvement",
            "strengths": site_summary.get("strengths", []) or [f"Core promise for {value_prop}"],
            "gaps": site_summary.get("weaknesses", []) or ["Proof density is low"],
            "recommendation": "Elevate proof above the fold and sharpen CTA language.",
        }

        # 2. LinkedIn Channel (Inferred)
        linkedin = {
            "channel": "LinkedIn",
            "score": 5.5,
            "performance_label": "inferred",
            "strengths": ["High B2B authority potential"],
            "gaps": ["Unknown messaging alignment"],
            "recommendation": "Synchronize company page headlines with the website's core value prop.",
        }

        # 3. Instagram Channel (Inferred)
        instagram = {
            "channel": "Instagram",
            "score": 5.0,
            "performance_label": "inferred",
            "strengths": ["Strong platform for visual portfolio/proof"],
            "gaps": ["Unclear funnel continuity from bio"],
            "recommendation": "Use link-in-bio to drive traffic directly to the highest-converting service page.",
        }

        return {"channels": [website, linkedin, instagram]}