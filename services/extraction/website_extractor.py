from __future__ import annotations

import re
from typing import Dict, Any, List

from services.extraction.base import BaseExtractor


class WebsiteExtractor(BaseExtractor):
    """
    Extract consultant-grade marketing signals from crawled website pages.
    """

    def extract(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        pages = (raw_data or {}).get("pages", []) or []
        if not pages:
            return {
                "site_description": "",
                "value_proposition": "",
                "services": [],
                "audience_signals": [],
                "trust_signals": [],
                "cta_signals": [],
                "page_map": {},
            }

        home_page = self._pick_homepage(pages)
        services_page = self._pick_page_type(pages, "services")

        site_description = self._build_site_description(home_page)
        value_proposition = self._build_value_proposition(home_page)
        services = self._extract_services(services_page or home_page)
        audience_signals = self._extract_audience_signals(pages)
        trust_signals = self._extract_trust_signals(pages)
        cta_signals = self._extract_cta_signals(pages)
        page_map = self._build_page_map(pages)

        return {
            "site_description": site_description,
            "value_proposition": value_proposition,
            "services": services,
            "audience_signals": audience_signals,
            "trust_signals": trust_signals,
            "cta_signals": cta_signals,
            "page_map": page_map,
        }

    # -----------------------------
    # Core signal builders
    # -----------------------------

    def _build_site_description(self, page: Dict[str, Any]) -> str:
        title = page.get("title", "")
        meta_description = page.get("meta_description", "")
        h1 = (page.get("headings", {}) or {}).get("h1", [])

        parts = [p for p in [title, meta_description, h1[0] if h1 else ""] if p]
        if not parts:
            return self._first_sentence(page.get("visible_text", ""))

        return self._normalize_whitespace(" — ".join(parts[:3]))

    def _build_value_proposition(self, page: Dict[str, Any]) -> str:
        h1 = (page.get("headings", {}) or {}).get("h1", [])
        if h1:
            return h1[0]

        meta = page.get("meta_description", "")
        if meta:
            return meta

        return self._first_sentence(page.get("visible_text", ""))

    def _extract_services(self, page: Dict[str, Any]) -> List[str]:
        headings = page.get("headings", {}) or {}
        candidates: List[str] = []

        for heading in headings.get("h2", []):
            candidates.extend(self._split_items(heading))

        if not candidates:
            for heading in headings.get("h1", []):
                candidates.extend(self._split_items(heading))

        if not candidates:
            for sentence in self._sentences(page.get("visible_text", "")):
                sentence_l = sentence.lower()
                if "we offer" in sentence_l or "we provide" in sentence_l or "our services" in sentence_l:
                    candidates.extend(self._split_items(sentence))

        cleaned = [c for c in candidates if c]
        return self._dedupe_preserve_order(cleaned)

    def _extract_audience_signals(self, pages: List[Dict[str, Any]]) -> List[str]:
        patterns = [
            r"\bfor ([^.,;]{3,60})",
            r"\bhelping ([^.,;]{3,60})",
            r"\bdesigned for ([^.,;]{3,60})",
            r"\bideal for ([^.,;]{3,60})",
        ]
        signals: List[str] = []

        for page in pages:
            text = self._page_text(page)
            for pattern in patterns:
                for match in re.findall(pattern, text, flags=re.IGNORECASE):
                    signals.append(match.strip())

        audience_terms = [
            "teams",
            "businesses",
            "startups",
            "enterprises",
            "creators",
            "students",
            "professionals",
            "developers",
            "marketers",
            "agencies",
            "designers",
            "founders",
            "retailers",
            "operators",
        ]
        full_text = " ".join(self._page_text(page) for page in pages).lower()
        for term in audience_terms:
            if term in full_text:
                signals.append(term)

        return self._dedupe_preserve_order([s for s in signals if s])

    def _extract_trust_signals(self, pages: List[Dict[str, Any]]) -> List[str]:
        trust_markers = [
            "trusted",
            "trusted by",
            "proven",
            "certified",
            "certification",
            "testimonial",
            "testimonials",
            "case study",
            "case studies",
            "awards",
            "award",
            "reviews",
            "review",
            "clients",
            "partners",
            "partner",
            "years of experience",
        ]
        found: List[str] = []

        for page in pages:
            text = self._page_text(page).lower()
            for marker in trust_markers:
                if marker in text:
                    found.append(marker)

        return self._dedupe_preserve_order(found)

    def _extract_cta_signals(self, pages: List[Dict[str, Any]]) -> List[str]:
        cta_phrases = [
            "contact",
            "contact us",
            "get started",
            "book",
            "book a call",
            "book a demo",
            "request a demo",
            "call",
            "schedule",
            "whatsapp",
            "learn more",
            "sign up",
            "start free",
        ]
        found: List[str] = []

        for page in pages:
            text = self._page_text(page).lower()
            for phrase in cta_phrases:
                if phrase in text:
                    found.append(phrase)

        return self._dedupe_preserve_order(found)

    def _build_page_map(self, pages: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        page_map: Dict[str, Dict[str, Any]] = {}
        for page in pages:
            page_type = page.get("page_type", "other")
            page_map[page_type] = {
                "url": page.get("url", ""),
                "title": page.get("title", ""),
                "meta_description": page.get("meta_description", ""),
                "headings": page.get("headings", {}),
            }
        return page_map

    # -----------------------------
    # Helpers
    # -----------------------------

    def _pick_homepage(self, pages: List[Dict[str, Any]]) -> Dict[str, Any]:
        for page in pages:
            if page.get("page_type") == "home":
                return page
        return pages[0]

    def _pick_page_type(self, pages: List[Dict[str, Any]], page_type: str) -> Dict[str, Any] | None:
        for page in pages:
            if page.get("page_type") == page_type:
                return page
        return None

    def _page_text(self, page: Dict[str, Any]) -> str:
        headings = page.get("headings", {}) or {}
        parts = []
        parts.extend(headings.get("h1", []))
        parts.extend(headings.get("h2", []))
        parts.append(page.get("meta_description", ""))
        parts.append(page.get("visible_text", ""))
        return self._normalize_whitespace(" ".join(p for p in parts if p))

    def _split_items(self, text: str) -> List[str]:
        parts = re.split(r"[\|•/,\-:]", text)
        return [p.strip() for p in parts if len(p.strip()) > 2]

    def _sentences(self, text: str) -> List[str]:
        return [s.strip() for s in re.split(r"[.!?]\s+", text) if s.strip()]

    def _first_sentence(self, text: str) -> str:
        sentences = self._sentences(text)
        return sentences[0] if sentences else ""

    def _normalize_whitespace(self, text: str) -> str:
        return " ".join(text.split())

    def _dedupe_preserve_order(self, items: List[str]) -> List[str]:
        seen = set()
        deduped = []
        for item in items:
            if item in seen:
                continue
            seen.add(item)
            deduped.append(item)
        return deduped
