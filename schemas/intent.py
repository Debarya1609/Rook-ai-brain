from typing import Dict, Any, Optional
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field


class IntentType(str, Enum):
    INITIAL_ANALYSIS = "initial_analysis"
    MODIFY_NODE = "modify_node"


class BaseIntent(BaseModel):
    """
    Base intent shared by all requests coming into the AI-Brain.
    """

    intent_id: str = Field(..., description="Unique intent ID")
    intent_type: IntentType
    created_at: datetime = Field(default_factory=datetime.utcnow)


class InitialAnalysisIntent(BaseIntent):
    """
    Represents a fresh analysis request.
    """

    user_input: str = Field(
        ...,
        description="Raw user request (e.g., analyze my website)"
    )

    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Optional structured context (site, industry, etc.)"
    )


class ModificationIntent(BaseIntent):
    """
    Represents a Case-2 scoped modification request.
    """

    analysis_id: str = Field(
        ...,
        description="Root analysis ID being modified"
    )

    target_node_id: str = Field(
        ...,
        description="Node ID to be regenerated (e.g., A2_v1)"
    )

    instruction: str = Field(
        ...,
        description="User's modification instruction"
    )

    reason: Optional[str] = Field(
        default=None,
        description="Why the user wants this change"
    )
