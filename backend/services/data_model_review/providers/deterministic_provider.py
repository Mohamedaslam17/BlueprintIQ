import os
import io
from typing import Dict, Any, Optional, Union
from services.data_model_review.providers.base_provider import BaseDataModelReviewProvider
from services.data_model_review.ssa_extractor import SSAExtractor
from services.data_model_review.profiling_engine import ProfilingEngine
from services.data_model_review.dimensional_modeling_engine import DimensionalModelingEngine

class DeterministicDataModelReviewProvider(BaseDataModelReviewProvider):
    """
    Deterministic implementation of Data Model Review Provider.
    Consumes approved upstream contexts (Business Context, Requirement Context,
    Source Context, Source Profiles) from Project A to derive Kimball star schema (CDM/LDM/PDM).
    """

    def review(
        self,
        ssa_source: Optional[Union[str, bytes, io.BytesIO]] = None,
        business_context: Optional[Dict[str, Any]] = None,
        project_id: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
        dmr_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        options = options or {}
        
        # ---------------------------------------------------------------------
        # Case 1: Approved DMR Upstream Context Provided (Primary Architectural Path)
        # ---------------------------------------------------------------------
        if dmr_context:
            p_id = project_id or dmr_context.get("project_id", "project_unknown")
            b_ctx = dmr_context.get("business_context", {})
            s_ctx = dmr_context.get("source_context", {})
            p_meta = dmr_context.get("project_meta", options.get("project_meta", {}))
            profiles_map = dmr_context.get("source_data_profiles", {}).get("tables", {})
            snapshot = dmr_context.get("snapshot", {})

            # Prepare tables data for DimensionalModelingEngine
            ssa_data = {
                "tables_count": s_ctx.get("tables_count", len(s_ctx.get("tables", []))),
                "tables": s_ctx.get("tables", [])
            }

            # Derive Dimensional Models (CDM, LDM, PDM)
            modeler = DimensionalModelingEngine(ssa_data, b_ctx, project_meta=p_meta)
            model_result = modeler.generate_model()

            # Flatten profiles from live Project A DBSourceProfile
            flattened_profiles = []
            for t_name, cols in profiles_map.items():
                flattened_profiles.append({
                    "table_name": t_name,
                    "row_count": cols[0].get("row_count", 0) if cols else 0,
                    "columns": cols
                })

            # Consolidate results with upstream context snapshot metadata
            model_result["project_id"] = p_id
            model_result["source_profiles"] = flattened_profiles
            model_result["source_tables_count"] = len(ssa_data["tables"])
            model_result["total_source_records"] = sum(p["row_count"] for p in flattened_profiles)
            model_result["upstream_snapshot"] = snapshot
            model_result["provenance"] = "PROJECT_A_APPROVED_CONTEXT"

            return model_result

        # ---------------------------------------------------------------------
        # Case 2: Standalone / Legacy Spreadsheet Fallback (For offline unit tests only)
        # ---------------------------------------------------------------------
        if ssa_source is not None:
            if isinstance(ssa_source, str) and not os.path.exists(ssa_source):
                from services.storage_service import storage_service
                try:
                    ssa_source = storage_service.download_file_bytes(ssa_source)
                except Exception:
                    raise FileNotFoundError(f"SSA document not found at: {ssa_source}")

            project_meta = (options or {}).get("project_meta", {})
            business_context = business_context or {}
            p_id = project_id or "project_legacy"

            # 1. Extract source system metadata from SSA spreadsheet
            extractor = SSAExtractor(ssa_source)
            ssa_data = extractor.extract()

            # 2. Run synthetic data profiling (legacy only)
            profiler = ProfilingEngine(ssa_data["tables"])
            profiles = profiler.profile()

            # 3. Derive Dimensional Models (CDM, LDM, PDM)
            modeler = DimensionalModelingEngine(ssa_data, business_context, project_meta=project_meta)
            model_result = modeler.generate_model()

            # 4. Consolidate results
            model_result["project_id"] = p_id
            model_result["source_profiles"] = profiles
            model_result["source_tables_count"] = len(ssa_data["tables"])
            model_result["total_source_records"] = sum(p["row_count"] for p in profiles)
            model_result["provenance"] = "SPREADSHEET_EXTRACTION"

            return model_result

        raise ValueError("Either 'dmr_context' or 'ssa_source' must be provided to review data model.")
