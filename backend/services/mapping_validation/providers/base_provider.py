from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseMappingValidationProvider(ABC):
    """
    Abstract Base Class for Mapping Validation Providers.
    Decouples deterministic rule-based STTM analysis from future LLM-augmented providers.
    """

    @abstractmethod
    def validate(self, sttm_path: str, data_model_context: Dict[str, Any], business_context: Dict[str, Any], project_id: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Executes STTM Mapping Validation and Requirement Satisfaction
        grounded in the validated data model and business context.
        """
        pass
