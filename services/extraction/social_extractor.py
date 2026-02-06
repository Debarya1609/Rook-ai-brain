from __future__ import annotations

import re
from collections import Counter
from typing import Dict, List, Any

from services.extraction.base import BaseExtractor


class SocialExtractor(BaseExtractor):
    """
    Deterministic social media extractor.
    """

    def extract(self, pages: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not pages:
            return {
                "summary_text": "",
                "structure": {},
                "signals": self._empty_signals(),
            }

        captions = self._collect_captions(pages)
        full_text = " ".join(captions)

        voice = self._assess_voice_consistency(captions)
        authority = self._extract_authority_signals(full_text)
        engagement = self._extract_engagement_patterns(full_text)
        narrative = self._assess_narrative_coherence(captions)

        summary_text = self._build_summary(voice, authority, engagement, narrative)

        return {
            "summary_text": summary_text,
            "structure": {
                "post_count": len(captions),
            },
            "signals": {
                "voice_consistency": voice,
                "authority_signals": authority,
                "engagement_patterns": engagement,
                "narrative_coherence": narrative,
            },
        }

    # -----------------------------
    # Extraction helpers
    # -----------------------------

    def _collect_captions(self, pages: List[Dict[str, Any]]) -> List[str]:
        captions: List[str] = []
        for page in pages:
            metadata = page.get("metadata", {}) or {}
            recent = metadata.get("recent_post_captions", []) or []
            for caption in recent:
                if isinstance(caption, str):
                    captions.append(caption)
        return captions

    def _assess_voice_consistency(self, captions: List[str]) -> Dict[str, Any]:
        if not captions:
            return {"score": 0.0, "notes": "No captions available"}

        lengths = [len(c.split()) for c in captions]
        avg_len = sum(lengths) / len(lengths)
        variance = sum((l - avg_len) ** 2 for l in lengths) / len(lengths)

        # Lower variance implies more consistent voice length.
        score = max(0.0, 1.0 - (variance / (avg_len ** 2 + 1)))

        return {
            "score": round(score, 3),
            "avg_caption_length": round(avg_len, 1),
            "notes": "Based on caption length variance",
        }

    def _extract_authority_signals(self, text: str) -> List[str]:
        markers = [
            "featured in",
            "as seen in",
            "award",
            "awards",
            "certified",
            "partner",
            "partners",
            "press",
            "recognized",
            "official",
            "best-selling",
            "top-rated",
        ]
        lowered = text.lower()
        return [m for m in markers if m in lowered]

    def _extract_engagement_patterns(self, text: str) -> Dict[str, Any]:
        lowered = text.lower()

        question_marks = lowered.count("?")
        cta_phrases = [
            "comment",
            "tell us",
            "let us know",
            "share",
            "tag",
            "follow",
            "like",
            "dm",
            "message us",
        ]
        cta_hits = sum(1 for phrase in cta_phrases if phrase in lowered)

        hashtag_count = len(re.findall(r"#\w+", lowered))
        mention_count = len(re.findall(r"@\w+", lowered))

        return {
            "questions": question_marks,
            "cta_hits": cta_hits,
            "hashtag_count": hashtag_count,
            "mention_count": mention_count,
        }

    def _assess_narrative_coherence(self, captions: List[str]) -> Dict[str, Any]:
        if not captions:
            return {"score": 0.0, "notes": "No captions available"}

        words = re.findall(r"[a-zA-Z][a-zA-Z\-]{2,}", " ".join(captions).lower())
        if not words:
            return {"score": 0.0, "notes": "Insufficient text"}

        stopwords = {
            "the",
            "and",
            "for",
            "with",
            "that",
            "this",
            "from",
            "your",
            "you",
            "are",
            "our",
            "but",
            "not",
            "have",
            "has",
            "can",
            "get",
            "all",
            "more",
            "about",
            "into",
            "will",
            "their",
            "they",
            "them",
            "was",
            "were",
            "what",
            "when",
            "where",
            "who",
            "how",
            "why",
        }

        filtered = [w for w in words if w not in stopwords]
        counts = Counter(filtered)
        top = [word for word, _ in counts.most_common(5)]

        # Higher repetition of top terms implies a more coherent narrative focus.
        top_count = sum(counts[w] for w in top)
        total_count = sum(counts.values()) or 1
        score = top_count / total_count

        return {
            "score": round(score, 3),
            "top_terms": top,
            "notes": "Based on repetition of core terms",
        }

    def _empty_signals(self) -> Dict[str, Any]:
        return {
            "voice_consistency": {"score": 0.0, "notes": "No captions available"},
            "authority_signals": [],
            "engagement_patterns": {
                "questions": 0,
                "cta_hits": 0,
                "hashtag_count": 0,
                "mention_count": 0,
            },
            "narrative_coherence": {"score": 0.0, "notes": "No captions available"},
        }

    def _build_summary(
        self,
        voice: Dict[str, Any],
        authority: List[str],
        engagement: Dict[str, Any],
        narrative: Dict[str, Any],
    ) -> str:
        parts = []
        parts.append(f"Voice consistency score: {voice.get('score', 0)}")

        if authority:
            parts.append("Authority signals: " + ", ".join(authority))
        else:
            parts.append("Authority signals: none detected")

        parts.append(
            "Engagement patterns: "
            f"questions={engagement.get('questions', 0)}, "
            f"cta_hits={engagement.get('cta_hits', 0)}, "
            f"hashtags={engagement.get('hashtag_count', 0)}, "
            f"mentions={engagement.get('mention_count', 0)}"
        )

        parts.append(
            "Narrative coherence score: " + str(narrative.get("score", 0))
        )

        return ". ".join(parts)
