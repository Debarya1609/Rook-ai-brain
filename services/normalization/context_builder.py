from __future__ import annotations

from typing import Dict, Any, List


class ContextBuilder:
    """
    Deterministic normalization layer for constructing analysis context.
    """

    def build(self, entry_type: str, raw_input: str, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        site_description = extracted_data.get("site_description", "")
        value_proposition = extracted_data.get("value_proposition", "")
        services = extracted_data.get("services", [])
        audience_signals = extracted_data.get("audience_signals", [])
        trust_signals = extracted_data.get("trust_signals", [])
        cta_signals = extracted_data.get("cta_signals", [])
        page_map = extracted_data.get("page_map", {})

        if not site_description:
            site_description = self._build_site_description(
                value_proposition=value_proposition,
                services=services,
            )

        headings = self._aggregate_headings(page_map)

        return {
            "site_description": site_description,
            "value_proposition": value_proposition,
            "services": services,
            "audience_signals": audience_signals,
            "trust_signals": trust_signals,
            "cta_signals": cta_signals,
            "page_map": page_map,
            "headings": headings,
            "source_type": entry_type,
            "source_url": raw_input,
        }

    def _build_site_description(self, value_proposition: str, services: List[str]) -> str:
        if value_proposition:
            if services:
                return f"{value_proposition} Services: {', '.join(services)}."
            return value_proposition
        if services:
            return f"Services: {', '.join(services)}."
        return ""

    def _aggregate_headings(self, page_map: Dict[str, Any]) -> Dict[str, List[str]]:
        headings = {"h1": [], "h2": []}
        if not isinstance(page_map, dict):
            return headings

        for page in page_map.values():
            if not isinstance(page, dict):
                continue
            page_headings = page.get("headings", {}) or {}
            if isinstance(page_headings, dict):
                headings["h1"].extend(page_headings.get("h1", []) or [])
                headings["h2"].extend(page_headings.get("h2", []) or [])

        return {
            "h1": self._dedupe_preserve_order([h for h in headings["h1"] if isinstance(h, str)]),
            "h2": self._dedupe_preserve_order([h for h in headings["h2"] if isinstance(h, str)]),
        }

    def _dedupe_preserve_order(self, items: List[str]) -> List[str]:
        seen = set()
        deduped = []
        for item in items:
            if item in seen:
                continue
            seen.add(item)
            deduped.append(item)
        return deduped
