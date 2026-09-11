from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseDataModelReviewProvider(ABC):
    """
    Abstract Base Class for Data Model Review Providers.
    Decouples deterministic rule-based analysis from future LLM-augmented providers.
    """

    @abstractmethod
    def review(
        self,
        ssa_source: Optional[Any] = None,
        business_context: Optional[Dict[str, Any]] = None,
        project_id: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
        dmr_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Executes Data Model Review against approved upstream contexts
        (or source system analysis document/schema).
        """
        pass
