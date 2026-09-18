import os
import re
import io
from typing import Dict, List, Any, Optional, Union, BinaryIO
import docx
from docx.text.paragraph import Paragraph
from docx.table import Table

class DocumentExtractor:
    """
    Extracts structured content, sections, paragraphs, and tables from a BRD document (.docx)
    while preserving document hierarchy, table schemas, and exact evidence locations.
    Supports file paths, raw bytes, and file-like stream objects.
    """

    def __init__(self, source: Union[str, bytes, io.BytesIO, BinaryIO], filename: Optional[str] = None):
        self.source = source
        self.filename = filename or (os.path.basename(source) if isinstance(source, str) else "BRD.docx")
        self.raw_bytes = None
        
        if isinstance(source, bytes):
            self.raw_bytes = source
            self.stream = io.BytesIO(source)
        elif isinstance(source, str):
            if not os.path.exists(source):
                raise FileNotFoundError(f"BRD document not found at: {source}")
            self.stream = source
        else:
            self.stream = source

    def extract(self) -> Dict[str, Any]:
        doc = docx.Document(self.stream)

        metadata = {}
        sections = []
        current_section = {
            "title": "Document Information",
            "level": 1,
            "paragraphs": [],
            "tables": []
        }
        all_paragraphs = []
        all_tables = []

        # Iterate sequentially through the document body elements
        for element in doc.element.body:
            if element.tag.endswith('p'):
                p = Paragraph(element, doc)
                text = p.text.strip()
                if not text:
                    continue

                style_name = p.style.name if p.style else ""
                
                # Check if paragraph represents a heading
                heading_match = re.match(r'^(\d+(\.\d+)*)\s+(.+)$', text)
                is_heading_style = style_name.lower().startswith('heading')

                if heading_match or is_heading_style:
                    # Finalize current section
                    if current_section["paragraphs"] or current_section["tables"]:
                        sections.append(current_section)

                    level = 1
                    if heading_match:
                        level = len(heading_match.group(1).split('.'))
                    elif is_heading_style:
                        digits = re.findall(r'\d+', style_name)
                        level = int(digits[0]) if digits else 1

                    current_section = {
                        "title": text,
                        "level": level,
                        "paragraphs": [],
                        "tables": []
                    }
                else:
                    para_obj = {
                        "text": text,
                        "style": style_name,
                        "section": current_section["title"]
                    }
                    current_section["paragraphs"].append(para_obj)
                    all_paragraphs.append(para_obj)

            elif element.tag.endswith('tbl'):
                t = Table(element, doc)
                if not t.rows:
                    continue

                # Extract table headers and rows
                raw_headers = [c.text.strip().replace('\n', ' ') for c in t.rows[0].cells]
                rows = []
                for row_idx, row in enumerate(t.rows[1:], start=1):
                    row_dict = {}
                    for col_idx, cell in enumerate(row.cells):
                        col_name = raw_headers[col_idx] if col_idx < len(raw_headers) else f"col_{col_idx}"
                        row_dict[col_name] = cell.text.strip()
                    rows.append(row_dict)

                tbl_obj = {
                    "index": len(all_tables),
                    "headers": raw_headers,
                    "rows": rows,
                    "row_count": len(rows),
                    "section": current_section["title"]
                }
                current_section["tables"].append(tbl_obj)
                all_tables.append(tbl_obj)

        if current_section["paragraphs"] or current_section["tables"]:
            sections.append(current_section)

        # Index known domain entities, rules, requirements from extracted tables & paragraphs
        indexed = self._index_document_artifacts(sections, all_tables, all_paragraphs)

        file_size = 0
        if isinstance(self.source, str) and os.path.exists(self.source):
            file_size = os.path.getsize(self.source)
        elif self.raw_bytes:
            file_size = len(self.raw_bytes)

        return {
            "file_name": self.filename,
            "file_size": file_size,
            "sections": sections,
            "all_paragraphs": all_paragraphs,
            "all_tables": all_tables,
            "indexed_artifacts": indexed
        }

    def _index_document_artifacts(self, sections: List[Dict], tables: List[Dict], paragraphs: List[Dict]) -> Dict[str, Any]:
        """
        Dynamically indexes requirements, business rules, entities, objectives, pains, processes,
        and temporal/granularity specifications from the entire document content.
        """
        indexed = {
            "metadata": {},
            "pain_points": [],
            "objectives": [],
            "data_domains": [],
            "stakeholders": [],
            "functional_requirements": [],
            "non_functional_requirements": [],
            "business_rules": [],
            "business_entities": [],
            "reporting_requirements": [],
            "assumptions": [],
            "constraints": [],
            "dependencies": [],
            "risks": [],
            "success_criteria": [],
            "raw_text_by_section": {},
            "concept_mentions": {},
            "temporal_constraints": [],
            "granularity_specifications": []
        }

        # Build raw text map for fast full-text searching
        for sec in sections:
            sec_text = " ".join([p["text"] for p in sec["paragraphs"]])
            indexed["raw_text_by_section"][sec["title"]] = sec_text

        # Classify tables by header signatures and content patterns
        for tbl in tables:
            headers_lower = [h.lower() for h in tbl["headers"]]
            headers_str = " ".join(headers_lower)
            sec_name = tbl.get("section", "")

            # 1. Document Info / Metadata
            if "document title" in headers_str or "project name" in headers_str:
                for r in tbl["rows"]:
                    for k, v in r.items():
                        if k and v:
                            indexed["metadata"][k] = v

            # 2. Objectives (Checked before generic pain keywords)
            elif "objective id" in headers_lower or ("objective" in headers_lower and "business pain addressed" in headers_lower):
                for r in tbl["rows"]:
                    indexed["objectives"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 3. Pain Points
            elif "pain point" in headers_lower or "pain" in headers_str:
                for r in tbl["rows"]:
                    indexed["pain_points"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 4. Data Domains / Scope
            elif "data domain" in headers_str:
                for r in tbl["rows"]:
                    indexed["data_domains"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 5. Stakeholders
            elif "stakeholder title" in headers_str or "responsibility" in headers_str:
                for r in tbl["rows"]:
                    indexed["stakeholders"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 6. Non-Functional Requirements
            elif "nfr id" in headers_lower or "nfr" in headers_str:
                for r in tbl["rows"]:
                    indexed["non_functional_requirements"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 7. Functional Requirements (Generic table matches)
            elif (
                "fr id" in headers_lower or 
                "requirement id" in headers_lower or 
                "req id" in headers_lower or 
                "requirement description and business traceability" in headers_str or
                ("requirement" in headers_str and ("description" in headers_str or "category" in headers_str or "statement" in headers_str))
            ) and "nfr" not in headers_str:
                for r in tbl["rows"]:
                    indexed["functional_requirements"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 8. Business Rules (Generic table matches)
            elif (
                "br id" in headers_str or 
                "rule id" in headers_str or 
                "rule definition" in headers_str or 
                ("rule" in headers_str and ("statement" in headers_str or "name" in headers_str or "description" in headers_str)) or
                "rule" in sec_name.lower()
            ):
                for r in tbl["rows"]:
                    indexed["business_rules"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 9. Business Entities (Detail property tables e.g. Carrier, Airport, Customer, etc.)
            elif ("property" in headers_lower and "detail" in headers_lower) or ("entity" in sec_name.lower()):
                entity_name = re.sub(r'^\d+(\.\d+)*\s*', '', sec_name).strip()
                entity_props = {r.get(tbl["headers"][0], ""): r.get(tbl["headers"][1] if len(tbl["headers"]) > 1 else "", "") for r in tbl["rows"]}
                indexed["business_entities"].append({
                    "entity_name": entity_name,
                    "properties": entity_props,
                    "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                })

            # 10. Reporting Requirements (Attribute/Detail tables)
            elif "attribute" in headers_lower and "detail" in headers_lower:
                report_props = {r.get("Attribute", ""): r.get("Detail", "") for r in tbl["rows"]}
                indexed["reporting_requirements"].append({
                    "report_props": report_props,
                    "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                })

            # 11. Assumptions
            elif "assumption statement" in headers_str:
                for r in tbl["rows"]:
                    indexed["assumptions"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 12. Constraints
            elif "constraint description" in headers_str:
                for r in tbl["rows"]:
                    indexed["constraints"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 13. Dependencies
            elif "dependency" in headers_str:
                for r in tbl["rows"]:
                    indexed["dependencies"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 14. Risks
            elif "risk id" in headers_str or "risk description" in headers_str:
                for r in tbl["rows"]:
                    indexed["risks"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

            # 15. Success Criteria
            elif "definition of success" in headers_str or "sc id" in headers_str:
                for r in tbl["rows"]:
                    indexed["success_criteria"].append({
                        "data": r,
                        "location": f"Section '{sec_name}', Table {tbl['index'] + 1}"
                    })

        # Also scan narrative paragraphs across ALL sections for semantic content & whole-document connections
        self._index_paragraph_semantics(paragraphs, indexed)

        return indexed

    def _index_paragraph_semantics(self, paragraphs: List[Dict], indexed: Dict[str, Any]):
        """
        Scans all document paragraphs for semantic markers of business rules, requirements,
        objectives, pain points, processes, and temporal/granularity specifications regardless of
        section headings (CONTENT MEANING > HEADING).
        """
        rule_patterns = [
            r'\b(must|shall|is required to|cannot|may only|will incur|mandatory|strictly prohibited)\b',
            r'\b(policy|threshold|retention period|cutoff time|sla|up to \d+ (hours|days|minutes))\b'
        ]
        req_patterns = [
            r'\b(users? (need|must be able to|should have the ability to)|system (shall|must|will provide))\b',
            r'\b(generate reports?|calculate|track and monitor|ingest and transform)\b'
        ]
        obj_patterns = [
            r'\b(the objective is|aims to|in order to improve|goal of this initiative|target outcome)\b',
            r'\b(primary objective|strategic goal|expected benefit)\b'
        ]
        pain_patterns = [
            r'\b(currently (unable|lacks|suffers from)|pain point|operational bottleneck|manual effort)\b',
            r'\b(data latency|inconsistent reporting|reconciliation errors)\b'
        ]
        temporal_patterns = [
            r'\b(\d+\s+years?\s+(of\s+)?(historical|history|data)|daily batch|hourly|near real[- ]time|effective date)\b',
            r'\b(historical reporting|retention period|preservation window)\b'
        ]
        grain_patterns = [
            r'\b(route[- ]level|by airport and country|per coupon|per ticket|per transaction|grain)\b',
            r'\b(line item level|flight instance|daily aggregate)\b'
        ]

        seen_rules = {b.get("data", {}).get("Rule Definition", "") for b in indexed["business_rules"] if isinstance(b.get("data"), dict)}
        seen_reqs = {r.get("data", {}).get("Requirement Description and Business Traceability", r.get("data", {}).get("Requirement Description", "")) for r in indexed["functional_requirements"] if isinstance(r.get("data"), dict)}

        for idx, p in enumerate(paragraphs, start=1):
            text = p.get("text", "").strip()
            if not text or len(text) < 15:
                continue
            sec_name = p.get("section", "General")
            loc = f"Section '{sec_name}', Paragraph {idx}"

            # Check for business rules in narrative
            if any(re.search(pat, text, re.IGNORECASE) for pat in rule_patterns):
                if text not in seen_rules:
                    rule_id = f"BR-P{len(indexed['business_rules']) + 1:03d}"
                    indexed["business_rules"].append({
                        "data": {
                            "BR ID": rule_id,
                            "Business Rule Name": f"Rule from {sec_name}",
                            "Rule Definition": text
                        },
                        "location": loc,
                        "provenance": "DOCUMENT_PARAGRAPH"
                    })
                    seen_rules.add(text)

            # Check for functional requirements in narrative
            if any(re.search(pat, text, re.IGNORECASE) for pat in req_patterns):
                if text not in seen_reqs:
                    req_id = f"FR-P{len(indexed['functional_requirements']) + 1:03d}"
                    indexed["functional_requirements"].append({
                        "data": {
                            "FR ID": req_id,
                            "Requirement Name": f"Requirement from {sec_name}",
                            "Requirement Description and Business Traceability": text
                        },
                        "location": loc,
                        "provenance": "DOCUMENT_PARAGRAPH"
                    })
                    seen_reqs.add(text)

            # Check for objectives in narrative
            if any(re.search(pat, text, re.IGNORECASE) for pat in obj_patterns):
                indexed["objectives"].append({
                    "data": {
                        "Objective ID": f"OBJ-P{len(indexed['objectives']) + 1:03d}",
                        "Objective Description": text
                    },
                    "location": loc,
                    "provenance": "DOCUMENT_PARAGRAPH"
                })

            # Check for pain points in narrative
            if any(re.search(pat, text, re.IGNORECASE) for pat in pain_patterns):
                indexed["pain_points"].append({
                    "data": {
                        "Pain Point ID": f"PAIN-P{len(indexed['pain_points']) + 1:03d}",
                        "Pain Point": text
                    },
                    "location": loc,
                    "provenance": "DOCUMENT_PARAGRAPH"
                })

            # Check for temporal & history constraints
            if any(re.search(pat, text, re.IGNORECASE) for pat in temporal_patterns):
                indexed["temporal_constraints"].append({
                    "statement": text,
                    "location": loc
                })

            # Check for grain specifications
            if any(re.search(pat, text, re.IGNORECASE) for pat in grain_patterns):
                indexed["granularity_specifications"].append({
                    "statement": text,
                    "location": loc
                })
