import os
import json
import uuid
from datetime import datetime
from typing import Dict, Any
from urllib.parse import urlparse
from fastapi import APIRouter, BackgroundTasks, HTTPException

from orchestrator.orchestrator import Orchestrator
from services.crawling.website_crawler import WebsiteCrawler
from services.extraction.website_extractor import WebsiteExtractor
from services.normalization.context_builder import ContextBuilder
from schemas.intent import (
    InitialAnalysisIntent,
    ModificationIntent,
    IntentType,
)

# Supabase Client Integration
from supabase import create_client, Client

router = APIRouter()
orchestrator = Orchestrator()

# Initialize Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL else None

# -----------------------------
# Helper Utilities
# -----------------------------

def json_serializable(obj):
    """
    Helper to convert non-serializable objects (like datetime) to strings 
    before sending data to Supabase/JSON.
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)

# -----------------------------
# Background Worker Logic
# -----------------------------

def background_analysis_worker(project_id: int, user_input: str, context: Dict[str, Any]):
    """
    Executes the full reasoning chain and updates Supabase when finished.
    """
    try:
        # 1. Create the Intent for the AI Orchestrator
        intent = InitialAnalysisIntent(
            intent_id=f"init_{project_id}",
            intent_type=IntentType.INITIAL_ANALYSIS,
            user_input=user_input,
            context=context,
        )

        # 2. Run the full AI reasoning
        # Note: If you get 429 errors here, ensure your llm.py has retry logic!
        full_graph_output = orchestrator.handle_intent(intent)

        # 3. Extract the "Grand Totals"
        nodes = full_graph_output.get("nodes", [])
        exec_node = next((n for n in nodes if "EXEC_SUMMARY" in n['node_id']), None)
        exec_data = exec_node['output']['analysis'] if exec_node else {}
        
        # 4. CRITICAL FIX: Clean the data for JSON serialization
        # This prevents the "Object of type datetime is not JSON serializable" error
        clean_dashboard_data = json.loads(
            json.dumps(full_graph_output, default=json_serializable)
        )

        if supabase:
            # A. Update project status to 'Analyzed'
            supabase.table("projects").update({
                "status": "Analyzed"
            }).eq("project_id", project_id).execute()

            # B. Insert the detailed results
            supabase.table("analysis_results").insert({
                "project_id": project_id,
                "overall_score": exec_data.get("overall_score", 0.0),
                "summary": exec_data.get("summary", "Analysis Complete"),
                "dashboard_data": clean_dashboard_data 
            }).execute()

    except Exception as e:
        print(f"CRITICAL ERROR in AI Brain: {e}")
        if supabase:
            # Update status to 'Error' so the UI can stop the loading state
            supabase.table("projects").update({
                "status": "Error"
            }).eq("project_id", project_id).execute()

# -----------------------------
# API Endpoints
# -----------------------------

@router.post("/analyze")
async def run_initial_analysis(payload: Dict[str, Any], background_tasks: BackgroundTasks):
    project_id = payload.get("project_id")
    user_input = payload.get("user_input", "")
    context = payload.get("context", {}) or {}

    if not project_id:
        raise HTTPException(status_code=400, detail="project_id is required")

    background_tasks.add_task(background_analysis_worker, project_id, user_input, context)

    return {
        "status": "Accepted",
        "message": "Reasoning engine initialized",
        "project_id": project_id
    }

@router.post("/audience/regenerate")
def regenerate_audience(payload: Dict[str, Any]):
    """
    Handles Version 2/Modification requests.
    """
    # Updated to use uuid for unique intent tracking
    intent = ModificationIntent(
        intent_id=f"mod_{uuid.uuid4().hex[:8]}",
        intent_type=IntentType.MODIFY_NODE,
        analysis_id=payload["analysis_id"],
        target_node_id=payload["target_node_id"],
        instruction=payload["instruction"],
        reason=payload.get("reason"),
    )

    return orchestrator.handle_intent(intent)

@router.post("/test/crawl")
def test_crawl(payload: Dict[str, Any]):
    source = payload.get("source", "")
    if not source:
        return {"error": "No source URL provided"}
        
    crawler = WebsiteCrawler(config={"max_pages": 3, "max_depth": 1, "timeout": 10})
    extractor = WebsiteExtractor()
    context_builder = ContextBuilder()

    raw_data = crawler.crawl(source)
    extracted = extractor.extract(raw_data)

    return context_builder.build(
        entry_type="website",
        raw_input=source,
        extracted_data=extracted,
    )