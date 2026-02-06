from typing import Dict, Any
from urllib.parse import urlparse

from fastapi import APIRouter

from orchestrator.orchestrator import Orchestrator
from services.crawling.website_crawler import WebsiteCrawler
from services.extraction.website_extractor import WebsiteExtractor
from services.normalization.context_builder import ContextBuilder
from schemas.intent import (
    InitialAnalysisIntent,
    ModificationIntent,
    IntentType,
)

router = APIRouter()
orchestrator = Orchestrator()


@router.post("/analyze")
def run_initial_analysis(payload: Dict[str, Any]):
    """
    Run initial analysis.
    """
    user_input = payload.get("user_input", "")
    context = payload.get("context", {}) or {}

    intent = InitialAnalysisIntent(
        intent_id="init_1",
        intent_type=IntentType.INITIAL_ANALYSIS,
        user_input=user_input,
        context=context,
    )

    return orchestrator.handle_intent(intent)


@router.post("/audience/regenerate")
def regenerate_audience(payload: Dict[str, Any]):
    """
    Case-2 audience regeneration.
    """
    intent = ModificationIntent(
        intent_id="mod_1",
        intent_type=IntentType.MODIFY_NODE,
        analysis_id=payload["analysis_id"],
        target_node_id=payload["target_node_id"],
        instruction=payload["instruction"],
        reason=payload.get("reason"),
    )

    return orchestrator.handle_intent(intent)


@router.post("/analyze/source")
def analyze_source(payload: Dict[str, Any]):
    """
    Test-only endpoint for source analysis.
    """
    source = payload.get("source", "")
    return _ingest_website_source(source)


def _ingest_website_source(source: str) -> Dict[str, Any]:
    crawler = WebsiteCrawler(
        config={
            "max_pages": 6,
            "max_depth": 2,
            "timeout": 10,
        }
    )
    extractor = WebsiteExtractor()
    context_builder = ContextBuilder()

    raw_data = crawler.crawl(source)
    extracted = extractor.extract(raw_data)

    return context_builder.build(
        entry_type="website",
        raw_input=source,
        extracted_data=extracted,
    )


def _looks_like_url(value: str) -> bool:
    if not value:
        return False
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
