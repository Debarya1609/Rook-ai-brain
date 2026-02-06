from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseExtractor(ABC):
    """
    Abstract base class for deterministic extractors used by ROOK.
    """

    @abstractmethod
    def extract(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert raw crawler output into structured, deterministic signals.
        """
        raise NotImplementedError
