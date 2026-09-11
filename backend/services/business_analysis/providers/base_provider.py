from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseBusinessAnalysisProvider(ABC):
    """
    Abstract Base Class for Business Analysis Providers.
    Allows seamlessly swapping deterministic doc-analysis engines with future LLM/RAG pipelines
    without altering frontend, API routes, or data contracts.
    """

    @abstractmethod
    def analyze(self, document_path: str, project_id: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Executes Business Analysis assessment on the given BRD document using Knowledge Base standards.
        Returns a structured, evidence-based assessment result dictionary.
        """
        pass
