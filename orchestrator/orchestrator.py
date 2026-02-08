from typing import Dict, Any, List
from uuid import uuid4
from urllib.parse import urlparse
import time

# Data Ingestion Services
from services.crawling.website_crawler import WebsiteCrawler
from services.extraction.website_extractor import WebsiteExtractor
from services.normalization.context_builder import ContextBuilder

# Schemas
from schemas.intent import BaseIntent, IntentType, InitialAnalysisIntent, ModificationIntent
from schemas.node import ReasoningNode, NodeType
from memory.analysis_graph import AnalysisGraph

# Core Analysis Modules
from core.analyze.audience import AudienceAnalyzer
from core.analyze.market import MarketAnalyzer
from core.analyze.competitors import CompetitorAnalyzer
from core.analyze.page_audit import PageAuditAnalyzer
from core.analyze.positioning import PositioningAnalyzer
from core.analyze.page_summary import PageSummaryAnalyzer
from core.analyze.site_summary import SiteSummaryAnalyzer
from core.analyze.channel_summary import ChannelSummaryAnalyzer
from core.analyze.strategic_constraint import StrategicConstraintAnalyzer
from core.analyze.executive_summary import ExecutiveSummaryAnalyzer

class Orchestrator:
    """
    Master controller for the ROOK AI-Brain.
    Coordinates the flow from raw data ingestion to deep strategic reasoning.
    """

    def __init__(self):
        self.analyses: Dict[str, AnalysisGraph] = {}

    # -----------------------------
    # Public entry point
    # -----------------------------

    def handle_intent(self, intent: BaseIntent) -> Dict[str, Any]:
        if intent.intent_type == IntentType.INITIAL_ANALYSIS:
            return self._handle_initial_analysis(intent)

        if intent.intent_type == IntentType.MODIFY_NODE:
            return self._handle_modification(intent)

        raise ValueError(f"Unsupported intent type: {intent.intent_type}")

    # -----------------------------
    # Initial analysis flow
    # -----------------------------

    def _handle_initial_analysis(self, intent: InitialAnalysisIntent) -> Dict[str, Any]:
        analysis_id = f"analysis_{uuid4().hex}"
        graph = AnalysisGraph(analysis_id=analysis_id)
        self.analyses[analysis_id] = graph

        context = intent.context or {
            "site_description": intent.user_input,
        }

        # 1. DATA INGESTION
        if self._is_website_input(intent.user_input, context):
            extracted_context = self._ingest_website_source(intent.user_input, context)
            context = {**context, **extracted_context}

        # ---------------------------------------------------------
        # SEQUENTIAL LAYERED REASONING (5s Cooldown between steps)
        # ---------------------------------------------------------
        DELAY = 5 

        # --- LAYER 1: FOUNDATION (Market Context) ---
        self._execute_audience(graph, context, 1)
        time.sleep(DELAY)
        
        self._execute_market(graph, context, 1)
        time.sleep(DELAY)
        
        self._execute_competitors(graph, context, 1)
        time.sleep(DELAY)

        # --- LAYER 2: STRUCTURAL (Direct Surface Audit) ---
        self._execute_positioning(graph, context, 1)
        time.sleep(DELAY)
        
        self._execute_page_audit(graph, context, 1)
        time.sleep(DELAY)

        # --- LAYER 3: SYNTHESIS (Aggregating Data) ---
        page_summary_output = self._execute_page_summary(graph, context, 1)
        context = {**context, "page_summaries": page_summary_output.get("pages", [])}
        time.sleep(DELAY)

        site_summary_output = self._execute_site_summary(graph, context, 1)
        context = {**context, "site_summary": site_summary_output}
        time.sleep(DELAY)

        channel_summary_output = self._execute_channel_summary(graph, context, 1)
        context = {**context, "channel_summaries": channel_summary_output.get("channels", [])}
        time.sleep(DELAY)

        # --- LAYER 4: STRATEGIC (Final Verdict) ---
        constraint_output = self._execute_strategic_constraint(graph, context, 1)
        context = {**context, "strategic_constraint": constraint_output}
        time.sleep(DELAY)

        # Final Capstone Synthesis
        self._execute_executive_summary(graph, context, 1)

        return {
            "analysis_id": analysis_id,
            "status": "completed",
            "nodes": [node.model_dump() for node in graph.list_active_nodes()],
        }

    # -----------------------------
    # Module Executors (Standardized)
    # -----------------------------

    def _execute_audience(self, graph, context, version):
        result = AudienceAnalyzer().analyze(context)
        node = self._create_node(f"AUDIENCE_v{version}", "analyze.audience", context, result, version)
        graph.add_node(node)

    def _execute_market(self, graph, context, version):
        result = MarketAnalyzer().analyze(context)
        node = self._create_node(f"MARKET_v{version}", "analyze.market", context, result, version)
        graph.add_node(node)

    def _execute_competitors(self, graph, context, version):
        result = CompetitorAnalyzer().analyze(context)
        node = self._create_node(f"COMPETITORS_v{version}", "analyze.competitors", context, result, version)
        graph.add_node(node)

    def _execute_positioning(self, graph, context, version):
        result = PositioningAnalyzer().analyze(context)
        node = self._create_node(f"POSITIONING_v{version}", "analyze.positioning", context, result, version)
        graph.add_node(node)

    def _execute_page_audit(self, graph, context, version):
        result = PageAuditAnalyzer().analyze(context)
        node = self._create_node(f"PAGE_AUDIT_v{version}", "analyze.page_audit", context, result, version)
        graph.add_node(node)

    def _execute_page_summary(self, graph, context, version):
        result = PageSummaryAnalyzer().analyze(context)
        node = self._create_node(f"PAGE_SUMMARY_v{version}", "analyze.page_summary", context, result, version)
        graph.add_node(node)
        return result.get("analysis", {})

    def _execute_site_summary(self, graph, context, version):
        result = SiteSummaryAnalyzer().analyze(context)
        node = self._create_node(f"SITE_SUMMARY_v{version}", "analyze.site_summary", context, result, version)
        graph.add_node(node)
        return result.get("analysis", {})

    def _execute_channel_summary(self, graph, context, version):
        result = ChannelSummaryAnalyzer().analyze(context)
        node = self._create_node(f"CHANNEL_SUMMARY_v{version}", "analyze.channel_summary", context, result, version)
        graph.add_node(node)
        return result.get("analysis", {})

    def _execute_strategic_constraint(self, graph, context, version):
        result = StrategicConstraintAnalyzer().analyze(context)
        node = self._create_node(f"STRATEGIC_CONSTRAINT_v{version}", "analyze.strategic_constraint", context, result, version)
        graph.add_node(node)
        return result.get("analysis", {})

    def _execute_executive_summary(self, graph, context, version):
        result = ExecutiveSummaryAnalyzer().analyze(context)
        node = self._create_node(f"EXEC_SUMMARY_v{version}", "analyze.executive_summary", context, result, version)
        graph.add_node(node)

    # -----------------------------
    # Utilities
    # -----------------------------

    def _create_node(self, node_id, module, inputs, output, version, change_reason=None) -> ReasoningNode:
        """Standardized node creator with optional change_reason."""
        return ReasoningNode(
            node_id=node_id,
            node_type=NodeType.ANALYZE,
            module=module,
            version=version,
            depends_on=[],
            inputs=inputs,
            output=output,
            change_reason=change_reason,
        )

    def _is_website_input(self, user_input: str, context: Dict[str, Any]) -> bool:
        if context.get("source_type") == "website": return True
        if not user_input: return False
        parsed = urlparse(user_input)
        return (parsed.scheme in {"http", "https"} and bool(parsed.netloc)) or ("." in user_input and " " not in user_input)

    def _ingest_website_source(self, user_input: str, context: Dict[str, Any]) -> Dict[str, Any]:
        source_url = context.get("source_url") or user_input
        crawler = WebsiteCrawler(config={"max_pages": 3, "max_depth": 1, "timeout": 10})
        extractor = WebsiteExtractor()
        context_builder = ContextBuilder()
        raw_data = crawler.crawl(source_url)
        extracted = extractor.extract(raw_data)
        return context_builder.build(entry_type="website", raw_input=source_url, extracted_data=extracted)