from __future__ import annotations

from collections import deque
from typing import Dict, Any, List, Set, Tuple
from urllib.parse import urljoin, urlparse, urldefrag

import requests
from bs4 import BeautifulSoup

from services.crawling.base import BaseCrawler


class WebsiteCrawler(BaseCrawler):
    """
    Controlled multi-page crawler for consultant-grade website analysis.
    """

    def crawl(self, source_url: str) -> Dict[str, Any]:
        start_url = self._normalize_url(source_url)
        if not start_url:
            return {"source_url": source_url, "pages": []}

        parsed_start = urlparse(start_url)
        base_netloc = parsed_start.netloc.lower()

        max_pages = int(self.max_pages or 6)
        max_depth = int(self.max_depth or 2)
        timeout = self.timeout or 10

        visited: Set[str] = set()
        pages: List[Dict[str, Any]] = []
        queue: deque[Tuple[str, int]] = deque([(start_url, 0)])

        while queue and len(pages) < max_pages:
            url, depth = queue.popleft()

            if url in visited:
                continue
            visited.add(url)

            if depth > max_depth:
                continue

            try:
                response = requests.get(url, timeout=timeout)
                response.raise_for_status()
                raw_html = response.text
            except Exception:
                continue

            soup = BeautifulSoup(raw_html, "html.parser")
            self._strip_non_visible(soup)

            title = self._get_title(soup)
            meta_description = self._get_meta_description(soup)
            headings = {
                "h1": self._extract_headings(soup, "h1"),
                "h2": self._extract_headings(soup, "h2"),
            }
            visible_text = self._get_visible_text(soup)
            page_type = self._classify_page(url, title)

            pages.append(
                {
                    "url": url,
                    "page_type": page_type,
                    "title": title,
                    "meta_description": meta_description,
                    "headings": headings,
                    "visible_text": visible_text,
                }
            )

            for link in self._extract_links(soup, url):
                normalized = self._normalize_url(link)
                if not normalized:
                    continue
                if not self._is_internal(normalized, base_netloc):
                    continue
                if self._is_asset_url(normalized):
                    continue
                if normalized not in visited:
                    queue.append((normalized, depth + 1))

        return {"source_url": start_url, "pages": pages}

    # -----------------------------
    # Helpers
    # -----------------------------

    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        links: List[str] = []
        for tag in soup.find_all("a", href=True):
            href = tag.get("href", "").strip()
            if not href:
                continue
            if href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:"):
                continue
            links.append(urljoin(base_url, href))
        return links

    def _is_internal(self, url: str, base_netloc: str) -> bool:
        parsed = urlparse(url)
        if not parsed.netloc:
            return False
        return parsed.netloc.lower() == base_netloc

    def _normalize_url(self, url: str) -> str:
        if not url:
            return ""
        normalized, _ = urldefrag(url.strip())
        parsed = urlparse(normalized)
        if not parsed.scheme and parsed.netloc:
            return f"https://{parsed.netloc}{parsed.path}"
        if not parsed.scheme and not parsed.netloc:
            if "." in normalized and " " not in normalized:
                return f"https://{normalized}"
        return normalized

    def _is_asset_url(self, url: str) -> bool:
        asset_exts = (
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".svg",
            ".webp",
            ".ico",
            ".css",
            ".js",
            ".map",
            ".pdf",
            ".zip",
            ".mp4",
            ".mp3",
        )
        return urlparse(url).path.lower().endswith(asset_exts)

    def _strip_non_visible(self, soup: BeautifulSoup) -> None:
        for tag in soup(["script", "style", "noscript", "template"]):
            tag.decompose()

    def _get_title(self, soup: BeautifulSoup) -> str:
        if soup.title and soup.title.string:
            return soup.title.string.strip()
        return ""

    def _get_meta_description(self, soup: BeautifulSoup) -> str:
        tag = soup.find("meta", attrs={"name": "description"})
        if tag and tag.get("content"):
            return tag["content"].strip()
        return ""

    def _extract_headings(self, soup: BeautifulSoup, tag_name: str) -> List[str]:
        headings = []
        for tag in soup.find_all(tag_name):
            text = tag.get_text(" ", strip=True)
            if text:
                headings.append(text)
        return headings

    def _get_visible_text(self, soup: BeautifulSoup) -> str:
        text = soup.get_text(separator=" ", strip=True)
        return " ".join(text.split())

    def _classify_page(self, url: str, title: str) -> str:
        path = urlparse(url).path.lower()
        title_l = title.lower() if title else ""

        if path in ("", "/") or "home" in title_l:
            return "home"
        if "about" in path or "about" in title_l or "company" in path or "team" in path:
            return "about"
        if "service" in path or "solutions" in path or "services" in title_l:
            return "services"
        if "contact" in path or "contact" in title_l:
            return "contact"
        return "other"
