from typing import Dict, Any, Optional
from services.project_readiness.providers.base_provider import BaseProjectReadinessProvider
from services.project_readiness.readiness_engine import ReadinessEngine

class DeterministicProjectReadinessProvider(BaseProjectReadinessProvider):
    """
    Deterministic implementation of the Project Readiness Provider.
    Consolidates stored database state from Business Analysis, Data Model Review,
    and Mapping Validation to generate the final readiness verdict and multi-dimensional scorecard for any project.
    """

    def evaluate(self, phase_contexts: Dict[str, Any], project_id: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        ba = phase_contexts.get("business_analysis", {})
        dmr = phase_contexts.get("data_model_review", {})
        mv = phase_contexts.get("mapping_validation", {})
        project_meta = (options or {}).get("project_meta", {})

        engine = ReadinessEngine(ba, dmr, mv, project_meta=project_meta)
        result = engine.compute_readiness()
        result["project_id"] = project_id
        return result
