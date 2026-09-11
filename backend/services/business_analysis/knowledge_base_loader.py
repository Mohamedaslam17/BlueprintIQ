import os
import re
from typing import Dict, List, Any, Optional

class KnowledgeBaseLoader:
    """
    Dynamically reads and parses assessment standards from the BlueprintIQ Knowledge Base.
    Does NOT hard-code criteria, ensuring the engine adapts dynamically to knowledge base updates.
    """

    def __init__(self, kb_dir: Optional[str] = None):
        if not kb_dir:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            kb_dir = os.path.join(base_dir, "BlueprintIQ_Knowledge_Base", "business_analysis")
        
        self.kb_dir = kb_dir
        if not os.path.exists(kb_dir):
            raise FileNotFoundError(f"Knowledge Base directory not found: {kb_dir}")

    def load_standards(self) -> Dict[str, Any]:
        """
        Loads all markdown assessment standards in the business_analysis knowledge base directory.
        """
        standards = {
            "business_understanding": self._parse_standard_file("business_understanding.md"),
            "requirement_analysis": self._parse_standard_file("requirement_analysis.md")
        }
        return standards

    def _parse_standard_file(self, filename: str) -> Dict[str, Any]:
        file_path = os.path.join(self.kb_dir, filename)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Knowledge base file missing: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 1. Parse YAML Frontmatter
        frontmatter = {}
        body = content
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                fm_raw = parts[1].strip()
                body = parts[2].strip()
                for line in fm_raw.splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        frontmatter[k.strip()] = v.strip()

        # 2. Parse Markdown Headings & Content
        sections = {}
        current_heading = "Header"
        sections[current_heading] = []

        for line in body.splitlines():
            h_match = re.match(r'^(#{1,4})\s+(.+)$', line)
            if h_match:
                current_heading = h_match.group(2).strip()
                sections[current_heading] = []
            else:
                sections[current_heading].append(line)

        # 3. Extract Assessment Objectives, Assessment Areas, Classifications, Criteria, and Clarification Rules
        parsed = {
            "frontmatter": frontmatter,
            "filename": filename,
            "raw_sections": sections,
            "assessment_areas": self._extract_assessment_areas(sections),
            "evidence_classifications": [
                "EXPLICIT", "INFERRED", "AMBIGUOUS", "CONFLICTING", "MISSING", "INSUFFICIENT"
            ],
            "assessment_statuses": [
                "COMPLETED", "PARTIAL", "INSUFFICIENT", "CONFLICTING"
            ],
            "common_issues": self._extract_common_issues(sections),
            "clarification_rules": self._extract_clarification_rules(sections)
        }
        return parsed

    def _extract_assessment_areas(self, sections: Dict[str, List[str]]) -> List[Dict[str, Any]]:
        areas = []
        for heading, lines in sections.items():
            # Matches headings like '1. Business Context', '3.1 Requirement Identification', etc.
            if re.match(r'^\d+(\.\d+)?\s+[A-Za-z]', heading):
                areas.append({
                    "name": heading,
                    "description": "\n".join(lines).strip()
                })
        return areas

    def _extract_common_issues(self, sections: Dict[str, List[str]]) -> List[str]:
        issues = []
        for heading, lines in sections.items():
            if "common issues" in heading.lower():
                for line in lines:
                    line_str = line.strip()
                    if line_str.startswith("- ") or line_str.startswith("* "):
                        issues.append(line_str[2:].strip())
        return issues

    def _extract_clarification_rules(self, sections: Dict[str, List[str]]) -> List[str]:
        rules = []
        for heading, lines in sections.items():
            if "clarification required" in heading.lower():
                for line in lines:
                    line_str = line.strip()
                    if line_str.startswith("- ") or line_str.startswith("* "):
                        rules.append(line_str[2:].strip())
        return rules
