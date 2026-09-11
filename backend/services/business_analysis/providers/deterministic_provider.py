import os
import io
from typing import Dict, Any, Optional, Union
from services.business_analysis.providers.base_provider import BaseBusinessAnalysisProvider
from services.business_analysis.document_extractor import DocumentExtractor
from services.business_analysis.knowledge_base_loader import KnowledgeBaseLoader
from services.business_analysis.assessment_engine import AssessmentEngine

class DeterministicBusinessAnalysisProvider(BaseBusinessAnalysisProvider):
    """
    Deterministic implementation of the Business Analysis Provider.
    Extracts content from BRD document, parses assessment standards from the Knowledge Base,
    and runs the AssessmentEngine to generate an evidence-grounded assessment for any project.
    """

    def __init__(self, kb_dir: Optional[str] = None):
        self.kb_loader = KnowledgeBaseLoader(kb_dir=kb_dir)

    def analyze(self, document_source: Union[str, bytes, io.BytesIO], project_id: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if isinstance(document_source, str) and not os.path.exists(document_source):
            # Check if it's a storage ref that needs download
            from services.storage_service import storage_service
            try:
                document_source = storage_service.download_file_bytes(document_source)
            except Exception:
                raise FileNotFoundError(f"BRD document not found at: {document_source}")

        project_meta = (options or {}).get("project_meta", {})

        # 1. Extract BRD document structure & artifacts
        extractor = DocumentExtractor(document_source)
        extracted_doc = extractor.extract()

        # 2. Load Assessment Standards from Knowledge Base
        standards = self.kb_loader.load_standards()

        # 3. Execute Generic Assessment Engine
        engine = AssessmentEngine(extracted_doc, standards, project_id, project_meta=project_meta)
        result = engine.run_assessment()

        return result
