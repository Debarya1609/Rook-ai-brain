from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseCrawler(ABC):
    """
    Abstract base class for crawlers used by ROOK.
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Create a crawler with shared configuration.

        Expected config keys:
        - max_pages: int
        - max_depth: int
        - timeout: float | int (seconds)
        """
        self.config = config
        self.max_pages = config.get("max_pages")
        self.max_depth = config.get("max_depth")
        self.timeout = config.get("timeout")

    @abstractmethod
    def crawl(self, source: str) -> Dict[str, Any]:
        """
        Crawl the provided source and return raw structured data.
        """
        raise NotImplementedError
