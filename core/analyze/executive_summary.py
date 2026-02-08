from typing import Dict, Any, List
import json
from services.llm import LLMClient

class ExecutiveSummaryAnalyzer:
    """
    Final synthesis engine for the ROOK AI-Brain.
    Aggregates all upstream node data into a cohesive executive report.
    """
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
        except Exception as e:
            print(f"ExecutiveSummary Error: {e}")
            parsed = self._mock_summary(context)
            source = "mock"

        return {
            "type": "executive_summary",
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
You are a senior marketing executive (CMO level). Your goal is to provide a final strategic verdict.

GLOBAL INTERPRETATION RULE:
- site_summary: the detailed audit of the primary web presence.
- channel_summaries: performance metrics across social/external platforms.
- strategic_constraint: the single biggest hurdle preventing growth.

TASK DEFINITION:
Synthesize ONLY validated findings. If upstream analyzers (Site/Channel) showed uncertainty, do not mask it. 
If content is missing, explicitly state that no business context can be determined.

USER:
Return a JSON object with this exact structure:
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
        """Safely parses JSON and ensures specific keys exist for the UI."""
        try:
            clean_output = raw_output.strip().replace("```json", "").replace("```", "")
            parsed = json.loads(clean_output)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass

        return {
            "overall_score": 0.0,
            "summary": "Strategic overview currently unavailable.",
            "key_wins": [],
            "primary_blocker": "Data synthesis error.",
            "next_best_action": "Retry the analysis or check the target URL."
        }

    # -----------------------------
    # Mock fallback (Hackathon Logic)
    # -----------------------------

    def _mock_summary(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Calculates a simulated score based on upstream node results."""
        site_summary = context.get("site_summary", {}) or {}
        channel_summaries = context.get("channel_summaries", []) or []
        constraint = context.get("strategic_constraint", {}) or {}

        # Heuristic scoring logic
        site_score = float(site_summary.get("site_score", 6.0))
        channel_scores = [c.get("score", 0.0) for c in channel_summaries if isinstance(c, dict)]
        
        if channel_scores:
            overall_score = (site_score + (sum(channel_scores) / len(channel_scores))) / 2
        else:
            overall_score = site_score
        
        overall_score = max(0.0, min(10.0, round(overall_score, 1)))

        return {
            "overall_score": overall_score,
            "summary": "The brand shows promise but lacks the high-fidelity proof required for top-tier conversion.",
            "key_wins": ["Initial value proposition is clear", "Market fit is observable"],
            "primary_blocker": constraint.get("constraint") or "Messaging-Audience mismatch.",
            "next_best_action": constraint.get("what_to_fix_first") or "Improve social proof visibility."
        }

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        signals = sum(1 for k in ["site_summary", "channel_summaries", "strategic_constraint"] if context.get(k))
        if signals >= 3: return "high"
        if signals == 2: return "medium"
        return "low"