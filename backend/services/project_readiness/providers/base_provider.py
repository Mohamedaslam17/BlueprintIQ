from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseProjectReadinessProvider(ABC):
    """
    Abstract Base Class for Project Readiness Providers.
    Decouples deterministic consolidation from future LLM-augmented providers.
    """

    @abstractmethod
    def evaluate(self, phase_contexts: Dict[str, Any], project_id: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Executes end-to-end Project Readiness assessment across all previous phases.
        """
        pass
