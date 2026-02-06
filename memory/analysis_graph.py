from typing import Dict, List, Optional
from schemas.node import ReasoningNode, NodeStatus


class AnalysisGraph:
    """
    Stores and manages the reasoning graph for a single analysis.

    This enables:
    - Partial regeneration (Case-2)
    - Dependency tracking
    - Node versioning
    """

    def __init__(self, analysis_id: str):
        self.analysis_id = analysis_id

        # All nodes by node_id (A2_v1, E1_v2, etc.)
        self.nodes: Dict[str, ReasoningNode] = {}

        # Logical node key -> active node_id
        # Example: "analyze.audience" -> "A2_v2"
        self.active_nodes: Dict[str, str] = {}

        # Reverse dependency map
        # Example: "A2_v1" -> ["E1_v1", "C1_v1"]
        self.dependents: Dict[str, List[str]] = {}

    # -----------------------------
    # Node management
    # -----------------------------

    def add_node(self, node: ReasoningNode) -> None:
        """
        Add a new reasoning node to the graph.
        """
        self.nodes[node.node_id] = node
        self.active_nodes[node.module] = node.node_id

        for parent_id in node.depends_on:
            self.dependents.setdefault(parent_id, []).append(node.node_id)

    def get_node(self, node_id: str) -> Optional[ReasoningNode]:
        return self.nodes.get(node_id)

    def get_active_node_by_module(self, module: str) -> Optional[ReasoningNode]:
        node_id = self.active_nodes.get(module)
        if not node_id:
            return None
        return self.nodes.get(node_id)

    # -----------------------------
    # Invalidation logic
    # -----------------------------

    def invalidate_node(self, node_id: str) -> List[str]:
        """
        Invalidate a node and all downstream dependents.

        Returns:
            List of node_ids that were invalidated.
        """
        invalidated = []

        def _invalidate(current_id: str):
            node = self.nodes.get(current_id)
            if not node or node.status != NodeStatus.ACTIVE:
                return

            # Mark node as invalidated
            self.nodes[current_id] = node.copy(
                update={"status": NodeStatus.INVALIDATED}
            )
            invalidated.append(current_id)

            # Recursively invalidate dependents
            for child_id in self.dependents.get(current_id, []):
                _invalidate(child_id)

        _invalidate(node_id)
        return invalidated

    # -----------------------------
    # Query helpers
    # -----------------------------

    def list_active_nodes(self) -> List[ReasoningNode]:
        """
        Return all currently active nodes.
        """
        return [
            self.nodes[node_id]
            for node_id in self.active_nodes.values()
            if node_id in self.nodes
        ]

    def list_all_nodes(self) -> List[ReasoningNode]:
        return list(self.nodes.values())
