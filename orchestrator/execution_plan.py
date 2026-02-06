from typing import Dict, List


class ExecutionPlanner:
    """
    Builds an ordered execution plan based on
    routed reasoning domains.
    """

    ANALYZE_MODULES = [
        "analyze.market",
        "analyze.audience",
        "analyze.competitors",
        "analyze.channels",
    ]

    EVALUATE_MODULES = [
        "evaluate.strategy",
        "evaluate.feasibility",
        "evaluate.risk",
    ]

    CREATE_MODULES = [
        "create.strategy",
        "create.roadmap",
        "create.messaging",
    ]

    def build_plan(self, routing: Dict[str, bool]) -> List[str]:
        """
        Build an ordered execution plan.

        Args:
            routing: Output from IntentRouter

        Returns:
            Ordered list of module identifiers
        """
        plan: List[str] = []

        if routing.get("analyze"):
            plan.extend(self.ANALYZE_MODULES)

        if routing.get("evaluate"):
            plan.extend(self.EVALUATE_MODULES)

        if routing.get("create"):
            plan.extend(self.CREATE_MODULES)

        return plan
