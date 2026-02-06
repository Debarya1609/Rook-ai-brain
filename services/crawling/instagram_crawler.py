from __future__ import annotations

import json
import re
from typing import Dict, List, Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from services.crawling.base import BaseCrawler


class InstagramCrawler(BaseCrawler):
    """
    Public Instagram profile crawler.

    Fetches the profile page only and extracts:
    - bio
    - highlights (best-effort, may be empty)
    - recent post captions (limited by max_pages)
    """

    def crawl(self, start_input: str) -> List[Dict[str, Any]]:
        profile_url = self._normalize_profile_url(start_input)
        if not profile_url:
            return []

        timeout = self.timeout or 10
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        }

        try:
            response = requests.get(profile_url, timeout=timeout, headers=headers)
            response.raise_for_status()
        except Exception:
            return []

        raw_html = response.text
        soup = BeautifulSoup(raw_html, "html.parser")
        self._strip_non_visible(soup)
        text_content = soup.get_text(separator=" ", strip=True)

        bio = self._extract_bio(soup, raw_html)
        highlights = self._extract_highlights(raw_html)
        captions = self._extract_captions(raw_html, max_items=int(self.max_pages or 0))

        metadata = {
            "title": (soup.title.string.strip() if soup.title and soup.title.string else ""),
            "meta_description": self._get_meta_description(soup),
            "bio": bio,
            "highlights": highlights,
            "recent_post_captions": captions,
        }

        return [
            {
                "url": profile_url,
                "raw_html": raw_html,
                "text_content": text_content,
                "metadata": metadata,
            }
        ]

    # -----------------------------
    # Helpers
    # -----------------------------

    def _normalize_profile_url(self, start_input: str) -> str:
        if not start_input:
            return ""

        parsed = urlparse(start_input)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}/"

        handle = start_input.strip().lstrip("@")
        if not handle:
            return ""
        return f"https://www.instagram.com/{handle}/"

    def _strip_non_visible(self, soup: BeautifulSoup) -> None:
        for tag in soup(["script", "style", "noscript", "template"]):
            tag.decompose()

    def _get_meta_description(self, soup: BeautifulSoup) -> str:
        tag = soup.find("meta", attrs={"name": "description"})
        if tag and tag.get("content"):
            return tag["content"].strip()
        return ""

    def _extract_bio(self, soup: BeautifulSoup, raw_html: str) -> str:
        # Prefer JSON-LD person description when available.
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.get_text() or "{}")
                if isinstance(data, dict) and data.get("@type") == "Person":
                    description = data.get("description")
                    if isinstance(description, str):
                        return description.strip()
            except Exception:
                continue

        # Fallback: meta description often includes bio.
        meta_desc = self._get_meta_description(soup)
        if meta_desc:
            return meta_desc

        # Last resort: attempt to find a "biography" field in embedded JSON.
        match = re.search(r'"biography":"(.*?)"', raw_html)
        if match:
            return self._unescape_json_string(match.group(1))

        return ""

    def _extract_highlights(self, raw_html: str) -> List[str]:
        # Highlights are not consistently present in public HTML; best-effort only.
        highlights: List[str] = []
        for match in re.findall(r'"title":"(.*?)","type":"highlight"', raw_html):
            text = self._unescape_json_string(match)
            if text:
                highlights.append(text)
        return self._dedupe_preserve_order(highlights)

    def _extract_captions(self, raw_html: str, max_items: int) -> List[str]:
        # Captions appear in embedded JSON as "text":"...".
        # This is best-effort and may include non-caption text; we dedupe and cap.
        matches = re.findall(r'"text":"(.*?)"', raw_html)
        captions: List[str] = []
        for match in matches:
            text = self._unescape_json_string(match).strip()
            if text:
                captions.append(text)

        captions = self._dedupe_preserve_order(captions)
        if max_items and max_items > 0:
            return captions[:max_items]
        return captions

    def _unescape_json_string(self, value: str) -> str:
        try:
            return json.loads(f'"{value}"')
        except Exception:
            return value

    def _dedupe_preserve_order(self, items: List[str]) -> List[str]:
        seen = set()
        deduped = []
        for item in items:
            if item in seen:
                continue
            seen.add(item)
            deduped.append(item)
        return deduped
