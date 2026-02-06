from typing import Dict, Any
from uuid import uuid4
from urllib.parse import urlparse

from schemas.intent import (
    BaseIntent,
    IntentType,
    InitialAnalysisIntent,
    ModificationIntent,
)
from schemas.node import ReasoningNode, NodeType
from memory.analysis_graph import AnalysisGraph
from orchestrator.intent_router import IntentRouter
from orchestrator.execution_plan import ExecutionPlanner
from core.analyze.audience import AudienceAnalyzer
from core.analyze.market import MarketAnalyzer
from core.analyze.page_audit import PageAuditAnalyzer
from core.analyze.positioning import PositioningAnalyzer
from core.analyze.page_summary import PageSummaryAnalyzer
from core.analyze.site_summary import SiteSummaryAnalyzer
from core.analyze.channel_summary import ChannelSummaryAnalyzer
from core.analyze.strategic_constraint import StrategicConstraintAnalyzer
from core.analyze.executive_summary import ExecutiveSummaryAnalyzer
from services.crawling.website_crawler import WebsiteCrawler
from services.extraction.website_extractor import WebsiteExtractor
from services.normalization.context_builder import ContextBuilder


class Orchestrator:
    """
    Master controller for the ROOK AI-Brain.

    Supports:
    - Initial analysis
    - Case-2 scoped audience regeneration
    """

    def __init__(self):
        self.analyses: Dict[str, AnalysisGraph] = {}
        self.intent_router = IntentRouter()
        self.execution_planner = ExecutionPlanner()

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

    def _handle_initial_analysis(
        self, intent: InitialAnalysisIntent
    ) -> Dict[str, Any]:
        analysis_id = f"analysis_{uuid4().hex}"
        graph = AnalysisGraph(analysis_id=analysis_id)
        self.analyses[analysis_id] = graph

        context = intent.context or {
            "site_description": intent.user_input,
        }

        if self._is_website_input(intent.user_input, context):
            extracted_context = self._ingest_website_source(intent.user_input, context)
            context = {**context, **extracted_context}

        self._execute_audience(
            graph=graph,
            context=context,
            version=1,
        )

        self._execute_market(
            graph=graph,
            context=context,
            version=1,
        )

        self._execute_positioning(
            graph=graph,
            context=context,
            version=1,
        )

        self._execute_page_audit(
            graph=graph,
            context=context,
            version=1,
        )

        page_summary_output = self._execute_page_summary(
            graph=graph,
            context=context,
            version=1,
        )
        context = {**context, "page_summaries": page_summary_output.get("pages", [])}

        site_summary_output = self._execute_site_summary(
            graph=graph,
            context=context,
            version=1,
        )
        context = {**context, "site_summary": site_summary_output}

        channel_summary_output = self._execute_channel_summary(
            graph=graph,
            context=context,
            version=1,
        )
        context = {**context, "channel_summaries": channel_summary_output.get("channels", [])}

        constraint_output = self._execute_strategic_constraint(
            graph=graph,
            context=context,
            version=1,
        )
        context = {**context, "strategic_constraint": constraint_output}

        self._execute_executive_summary(
            graph=graph,
            context=context,
            version=1,
        )

        return {
            "analysis_id": analysis_id,
            "status": "completed",
            "nodes": [node.model_dump() for node in graph.list_active_nodes()],
        }

    # -----------------------------
    # Case-2 modification flow (FIXED)
    # -----------------------------

    def _handle_modification(
        self, intent: ModificationIntent
    ) -> Dict[str, Any]:
        print("DEBUG: available analyses:", list(self.analyses.keys()))
        print("DEBUG: incoming analysis_id:", intent.analysis_id)

        graph = self.analyses.get(intent.analysis_id)
        if not graph:
            raise ValueError("Analysis not found")

        previous_node = graph.get_node(intent.target_node_id)
        if not previous_node:
            raise ValueError("Target node not found")

        context = previous_node.inputs.copy()
        context["target_hint"] = intent.instruction

        new_version = previous_node.version + 1

        invalidated_nodes = graph.invalidate_node(intent.target_node_id)

        if intent.target_node_id.startswith("MARKET_"):
            self._execute_market(
                graph=graph,
                context=context,
                version=new_version,
                change_reason=intent.reason,
            )

            return {
                "analysis_id": intent.analysis_id,
                "status": "market_regenerated",
                "invalidated_nodes": invalidated_nodes,
                "nodes": [node.model_dump() for node in graph.list_active_nodes()],
            }

        self._execute_audience(
            graph=graph,
            context=context,
            version=new_version,
            change_reason=intent.reason,
        )

        return {
            "analysis_id": intent.analysis_id,
            "status": "audience_regenerated",
            "invalidated_nodes": invalidated_nodes,
            "nodes": [node.model_dump() for node in graph.list_active_nodes()],
        }

    # -----------------------------
    # Module executor
    # -----------------------------

    def _execute_audience(
        self,
        graph: AnalysisGraph,
        context: Dict[str, Any],
        version: int,
        change_reason: str | None = None,
    ) -> None:
        analyzer = AudienceAnalyzer()
        output = analyzer.analyze(context)

        node = ReasoningNode(
            node_id=f"AUDIENCE_v{version}",
            node_type=NodeType.ANALYZE,
            module="analyze.audience",
            version=version,
            depends_on=[],
            inputs=context,
            output=output,
            change_reason=change_reason,
        )

        graph.add_node(node)

    def _execute_market(
        self,
        graph: AnalysisGraph,
        context: Dict[str, Any],
        version: int,
        change_reason: str | None = None,
    ) -> None:
        analyzer = MarketAnalyzer()
        output = analyzer.analyze(context)

        node = ReasoningNode(
            node_id=f"MARKET_v{version}",
            node_type=NodeType.ANALYZE,
            module="analyze.market",
            version=version,
            depends_on=[],
            inputs=context,
            output=output,
            change_reason=change_reason,
        )

        graph.add_node(node)

    def _execute_positioning(
        self,
        graph: AnalysisGraph,
        context: Dict[str, Any],
        version: int,
        change_reason: str | None = None,
    ) -> None:
        analyzer = PositioningAnalyzer()
        output = analyzer.analyze(context)

        node = ReasoningNode(
            node_id=f"POSITIONING_v{version}",
            node_type=NodeType.ANALYZE,
            module="analyze.positioning",
            version=version,
            depends_on=[],
            inputs=context,
            output=output,
            change_reason=change_reason,
        )

        graph.add_node(node)

    def _execute_page_audit(
        self,
        graph: AnalysisGraph,
        context: Dict[str, Any],
        version: int,
        change_reason: str | None = None,
    ) -> None:
        analyzer = PageAuditAnalyzer()
        output = analyzer.analyze(context)

        node = ReasoningNode(
            node_id=f"PAGE_AUDIT_v{version}",
            node_type=NodeType.ANALYZE,
            module="analyze.page_audit",
            version=version,
            depends_on=[],
            inputs=context,
            output=output,
            change_reason=change_reason,
        )

        graph.add_node(node)

    def _execute_page_summary(
        self,
        graph: AnalysisGraph,
        context: Dict[str, Any],
        version: int,
        change_reason: str | None = None,
    ) -> Dict[str, Any]:
        analyzer = PageSummaryAnalyzer()
        output = analyzer.analyze(context)

        node = ReasoningNode(
            node_id=f"PAGE_SUMMARY_v{version}",
            node_type=NodeType.ANALYZE,
            module="analyze.page_summary",
            version=version,
            depends_on=[],
            inputs=context,
            output=output,
            change_reason=change_reason,
        )

        graph.add_node(node)
        return output.get("analysis", {})

    def _execute_site_summary(
        self,
        graph: AnalysisGraph,
        context: Dict[str, Any],
        version: int,
        change_reason: str | None = None,
    ) -> Dict[str, Any]:
        analyzer = SiteSummaryAnalyzer()
        output = analyzer.analyze(context)

        node = ReasoningNode(
            node_id=f"SITE_SUMMARY_v{version}",
            node_type=NodeType.ANALYZE,
            module="analyze.site_summary",
            version=version,
            depends_on=[],
            inputs=context,
            output=output,
            change_reason=change_reason,
        )

        graph.add_node(node)
        return output.get("analysis", {})

    def _execute_channel_summary(
        self,
        graph: AnalysisGraph,
        context: Dict[str, Any],
        version: int,
        change_reason: str | None = None,
    ) -> Dict[str, Any]:
        analyzer = ChannelSummaryAnalyzer()
        output = analyzer.analyze(context)

        node = ReasoningNode(
            node_id=f"CHANNEL_SUMMARY_v{version}",
            node_type=NodeType.ANALYZE,
            module="analyze.channel_summary",
            version=version,
            depends_on=[],
            inputs=context,
            output=output,
            change_reason=change_reason,
        )

        graph.add_node(node)
        return output.get("analysis", {})

    def _execute_strategic_constraint(
        self,
        graph: AnalysisGraph,
        context: Dict[str, Any],
        version: int,
        change_reason: str | None = None,
    ) -> Dict[str, Any]:
        analyzer = StrategicConstraintAnalyzer()
        output = analyzer.analyze(context)

        node = ReasoningNode(
            node_id=f"STRATEGIC_CONSTRAINT_v{version}",
            node_type=NodeType.ANALYZE,
            module="analyze.strategic_constraint",
            version=version,
            depends_on=[],
            inputs=context,
            output=output,
            change_reason=change_reason,
        )

        graph.add_node(node)
        return output.get("analysis", {})

    def _execute_executive_summary(
        self,
        graph: AnalysisGraph,
        context: Dict[str, Any],
        version: int,
        change_reason: str | None = None,
    ) -> None:
        analyzer = ExecutiveSummaryAnalyzer()
        output = analyzer.analyze(context)

        node = ReasoningNode(
            node_id=f"EXEC_SUMMARY_v{version}",
            node_type=NodeType.ANALYZE,
            module="analyze.executive_summary",
            version=version,
            depends_on=[],
            inputs=context,
            output=output,
            change_reason=change_reason,
        )

        graph.add_node(node)
    # -----------------------------
    # Website ingestion
    # -----------------------------

    def _is_website_input(self, user_input: str, context: Dict[str, Any]) -> bool:
        if context.get("source_type") == "website":
            return True
        if not user_input:
            return False
        parsed = urlparse(user_input)
        if parsed.scheme in {"http", "https"} and bool(parsed.netloc):
            return True
        if not parsed.scheme and "." in user_input and " " not in user_input:
            return True
        return False

    def _ingest_website_source(self, user_input: str, context: Dict[str, Any]) -> Dict[str, Any]:
        source_url = context.get("source_url") or user_input

        crawler = WebsiteCrawler(
            config={
                "max_pages": 6,
                "max_depth": 2,
                "timeout": 10,
            }
        )
        extractor = WebsiteExtractor()
        context_builder = ContextBuilder()

        raw_data = crawler.crawl(source_url)
        extracted = extractor.extract(raw_data)

        return context_builder.build(
            entry_type="website",
            raw_input=source_url,
            extracted_data=extracted,
        )
