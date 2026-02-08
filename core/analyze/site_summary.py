import json
from typing import Dict, Any, List
from services.llm import LLMClient

class SiteSummaryAnalyzer:
    """
    Synthesizes all individual page summaries into a cohesive site-wide verdict.
    Identifies global patterns in narrative cohesion and conversion health.
    """

    def __init__(self):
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
            print(f"SiteSummary Error: {e}")
            parsed = self._mock_summary(context)
            source = "mock"

        return {
            "type": "site_summary",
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
You are a senior marketing analyst. Your task is to provide a site-wide synthesis of the brand's digital presence.

GLOBAL INTERPRETATION RULE:
- page_summaries: analysis of individual URLs.
- trust_signals: credibility markers across the site.
- cta_signals: conversion triggers observed.

TASK DEFINITION:
Synthesize strengths and weaknesses based ONLY on the provided page summaries. 
If content is thin, state explicitly that intent cannot be determined. 
Do not invent pricing or offerings not present in the signals.

USER:
Return ONLY a JSON object (no markdown) with this structure:
{{
  "site_score": float,
  "strengths": [str],
  "weaknesses": [str],
  "narrative_cohesion": str,
  "conversion_health": str
}}

Inputs:
page_summaries: {context.get("page_summaries", [])}
value_proposition: {context.get("value_proposition", "")}
trust_signals: {context.get("trust_signals", [])}
cta_signals: {context.get("cta_signals", [])}
"""

    def _parse_output(self, raw_output: str) -> Dict[str, Any]:
        try:
            clean_output = raw_output.strip().replace("```json", "").replace("```", "")
            return json.loads(clean_output)
        except Exception:
            return {
                "site_score": 0.0,
                "strengths": [],
                "weaknesses": [],
                "narrative_cohesion": "Parsing error in synthesis.",
                "conversion_health": "Check input data.",
            }

    # -----------------------------
    # Mock fallback (Hackathon Safety)
    # -----------------------------

    def _mock_summary(self, context: Dict[str, Any]) -> Dict[str, Any]:
        page_summaries = context.get("page_summaries", []) or []
        trust_signals = context.get("trust_signals", [])
        cta_signals = context.get("cta_signals", [])
        value_prop = context.get("value_proposition", "") or "the core offering"

        # Heuristic: Average the scores of individual pages
        clarity_scores = [
            p.get("clarity_score", 0.0) for p in page_summaries if isinstance(p, dict)
        ]
        avg_score = sum(clarity_scores) / len(clarity_scores) if clarity_scores else 6.0

        strengths: List[str] = []
        weaknesses: List[str] = []

        if avg_score >= 7.0:
            strengths.append("Consistent messaging across all indexed pages")
        else:
            weaknesses.append("Messaging clarity varies significantly by page")

        if trust_signals:
            strengths.append("Strong use of social proof and credibility cues")
        else:
            weaknesses.append("Lack of visible trust signals increases friction")

        return {
            "site_score": max(0.0, min(10.0, round(avg_score, 1))),
            "strengths": strengths or [f"Foundation established for {value_prop}"],
            "weaknesses": weaknesses or ["Market differentiation is currently too broad"],
            "narrative_cohesion": "The narrative is functional but lacks a compelling 'reason why' sequence.",
            "conversion_health": "Moderate. CTA visibility is present but trust density is too low for high-ticket conversion."
        }