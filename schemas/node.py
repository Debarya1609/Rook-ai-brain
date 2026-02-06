from typing import Any, Dict, List, Optional
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field


class NodeType(str, Enum):
    ANALYZE = "analyze"
    EVALUATE = "evaluate"
    CREATE = "create"


class NodeStatus(str, Enum):
    ACTIVE = "active"
    INVALIDATED = "invalidated"
    ARCHIVED = "archived"


class ReasoningNode(BaseModel):
    """
    A single reasoning unit in the ROOK AI-Brain.

    This represents ONE executed module
    (e.g., audience analysis, strategy evaluation).
    """

    # Identity
    node_id: str = Field(..., description="Unique node ID (e.g., A2_v1)")
    node_type: NodeType
    module: str = Field(..., description="Module path (e.g., analyze.audience)")
    version: int = Field(..., description="Incremental version number")

    # Graph structure
    depends_on: List[str] = Field(
        default_factory=list,
        description="Node IDs this node depends on"
    )

    # Inputs & outputs
    inputs: Dict[str, Any] = Field(
        default_factory=dict,
        description="Structured inputs used to execute this node"
    )
    output: Dict[str, Any] = Field(
        default_factory=dict,
        description="Final structured output of this node"
    )

    # Metadata
    status: NodeStatus = NodeStatus.ACTIVE
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None

    # Change tracking
    change_reason: Optional[str] = Field(
        default=None,
        description="Why this version was created (e.g., user refinement)"
    )

    class Config:
        frozen = True  # Nodes are immutable once created
