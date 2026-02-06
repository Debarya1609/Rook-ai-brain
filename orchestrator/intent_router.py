from typing import Dict

from schemas.intent import (
    BaseIntent,
    IntentType,
    InitialAnalysisIntent,
    ModificationIntent,
)


class IntentRouter:
    """
    Decides which reasoning domains should be activated
    based on the incoming intent.
    """

    def route(self, intent: BaseIntent) -> Dict[str, bool]:
        if intent.intent_type == IntentType.INITIAL_ANALYSIS:
            return self._route_initial_analysis(intent)

        if intent.intent_type == IntentType.MODIFY_NODE:
            return self._route_modification(intent)

        raise ValueError(f"Unsupported intent type: {intent.intent_type}")

    # -----------------------------
    # Routing strategies
    # -----------------------------

    def _route_initial_analysis(
        self, intent: InitialAnalysisIntent
    ) -> Dict[str, bool]:
        """
        Decide domains for a fresh analysis request.
        """
        text = intent.user_input.lower()

        return {
            "analyze": self._needs_analysis(text),
            "evaluate": self._needs_evaluation(text),
            "create": self._needs_creation(text),
        }

    def _route_modification(
        self, intent: ModificationIntent
    ) -> Dict[str, bool]:
        """
        Modifications never expand scope.
        They only re-run affected domains.
        """
        return {
            "analyze": True,
            "evaluate": True,
            "create": True,
        }

    # -----------------------------
    # Heuristic helpers
    # -----------------------------

    def _needs_analysis(self, text: str) -> bool:
        keywords = [
            "analyze",
            "analysis",
            "understand",
            "research",
            "audit",
            "breakdown",
        ]
        return any(k in text for k in keywords)

    def _needs_evaluation(self, text: str) -> bool:
        keywords = [
            "evaluate",
            "compare",
            "is this good",
            "feasible",
            "risk",
            "pros and cons",
        ]
        return any(k in text for k in keywords)

    def _needs_creation(self, text: str) -> bool:
        keywords = [
            "create",
            "build",
            "strategy",
            "plan",
            "roadmap",
            "recommend",
            "suggest",
        ]
        return any(k in text for k in keywords)
