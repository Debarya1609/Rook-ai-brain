from typing import Dict, Any, List

from services.llm import LLMClient


class PageSummaryAnalyzer:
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
            parsed = self._mock_summaries(context)
            source = "mock"

        return {
            "type": "page_summary",
            "source": source,
            "input_context": context,
            "analysis": parsed,
            "confidence_level": confidence,
        }

    def _build_prompt(self, context: Dict[str, Any]) -> str:
        return f"""
SYSTEM:
You are a senior marketing analyst. Follow the internal steps exactly.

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

Step 2: Page Intent Classification (MANDATORY)
- Home → What promise is made and how clear is it?
- About → What credibility is established?
- Services → What is actually being sold and to whom?
- Blog/Other → What authority or insight is demonstrated?

Step 3: Insight Construction
- Each page MUST answer its diagnostic question explicitly
- Home: diagnose whether the promise is clear, specific, outcome-oriented (do NOT restate the headline)
- About: diagnose credibility (who they are, why trust) (do NOT restate the value proposition)
- Services: diagnose what is sold and to whom; identify scope clarity and buyer fit
- Blog/Other: diagnose authority and insight depth; explain the strategic role of content
- If a page cannot answer its question, output “INSUFFICIENT EVIDENCE”
- Reusing the hero value proposition as a summary is FORBIDDEN
- Each page summary must be distinct and non-repetitive
 
Step 4: Scoring & Issues Enforcement
- If the diagnostic question is not clearly answered:
  - clarity_score MUST be below 7
  - conversion_readiness MUST be “medium” or “low”
  - issues MUST list the missing clarity explicitly
 - IF outcome is vague OR buyer cannot self-qualify:
   - clarity_score MUST be between 5.0 and 6.9
 - IF proof or differentiation is weak:
   - conversion_readiness MUST be "medium" or "low"
   - issues MUST list at least one concrete reason
 - If issues exist, conversion_readiness MUST NOT be "high"
 
Step 5: Forbidden Outputs
- Repeating the same summary across pages
- Reusing the hero value proposition
- Generic statements like “frames the brand”
 - Assigning clarity_score > 7 if specificity is missing
 - Assigning conversion_readiness = "high" if issues exist
 - Leaving issues empty when differentiation or proof is weak

Step 6: Self-Check (MANDATORY)
- Ask: “Could this page realistically convert a cold buyer?”
- If no → penalize scores and explain why in issues

Step 7: Confidence Calculation
- Default confidence is LOW
- Increase only when multiple independent signals support the same conclusion

USER:
Return a JSON object with this structure:
{{
  "pages": [
    {{
      "page_type": str,
      "url": str,
      "summary": str,
      "clarity_score": float,
      "conversion_readiness": "low" | "medium" | "high",
      "issues": [str]
    }}
  ]
}}

Signals:
page_map: {context.get("page_map", {})}
value_proposition: {context.get("value_proposition", "")}
trust_signals: {context.get("trust_signals", [])}
cta_signals: {context.get("cta_signals", [])}
source_url: {context.get("source_url", "")}
"""

    def _parse_output(self, raw_output: str) -> Dict[str, Any]:
        try:
            import json

            parsed = json.loads(raw_output)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
        return {"pages": []}

    def _mock_summaries(self, context: Dict[str, Any]) -> Dict[str, Any]:
        page_map = context.get("page_map", {}) or {}
        trust_signals = context.get("trust_signals", [])
        cta_signals = context.get("cta_signals", [])
        value_prop = context.get("value_proposition", "") or "the offering"

        pages: List[Dict[str, Any]] = []
        for page_type, page in page_map.items():
            if not isinstance(page, dict):
                continue
            title = page.get("title", "")
            headings = page.get("headings", {}) or {}
            h1 = headings.get("h1", []) or []
            h2 = headings.get("h2", []) or []
            meta = page.get("meta_description", "")
            has_copy = bool(title or h1 or h2 or meta)
            clarity = 4.5
            if has_copy:
                clarity += 2.0
            if h1:
                clarity += 1.0
            if meta:
                clarity += 0.5
            if trust_signals:
                clarity += 0.5
            clarity = max(0.0, min(10.0, round(clarity, 1)))

            readiness = "medium"
            if cta_signals:
                readiness = "high"
            if not cta_signals and page_type in {"home", "services", "contact"}:
                readiness = "low"

            issues: List[str] = []
            if not h1:
                issues.append("Missing or weak primary headline")
            if not trust_signals and page_type in {"home", "services"}:
                issues.append("Limited proof or credibility cues")
            if not cta_signals:
                issues.append("CTA visibility is weak")
            if not has_copy:
                issues.append("Surface text appears thin or inaccessible")

            summary = (
                f"{page_type.capitalize()} page frames {value_prop} with limited differentiation."
                if has_copy
                else f"{page_type.capitalize()} page lacks enough visible messaging to assess."
            )

            pages.append(
                {
                    "page_type": page_type,
                    "url": page.get("url", ""),
                    "summary": summary,
                    "clarity_score": clarity,
                    "conversion_readiness": readiness,
                    "issues": issues,
                }
            )

        return {"pages": pages}

    def _confidence_level(self, context: Dict[str, Any]) -> str:
        page_map = context.get("page_map", {}) or {}
        trust_signals = context.get("trust_signals", [])
        cta_signals = context.get("cta_signals", [])
        signal_count = 0
        if page_map:
            signal_count += 1
        if trust_signals:
            signal_count += 1
        if cta_signals:
            signal_count += 1
        if signal_count >= 3:
            return "high"
        if signal_count == 2:
            return "medium"
        return "low"
