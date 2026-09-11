import os
import io
import openpyxl
from typing import Dict, List, Any, Optional, Union, BinaryIO

class STTMExtractor:
    """
    Extracts structured source-to-target mapping metadata from STTM.xlsx.
    Parses both Dimension and Fact sheets into normalized mapping specifications.
    Supports file paths, raw bytes, and file-like stream objects.
    """

    def __init__(self, source: Union[str, bytes, io.BytesIO, BinaryIO], filename: Optional[str] = None):
        self.source = source
        self.filename = filename or (os.path.basename(source) if isinstance(source, str) else "STTM.xlsx")
        
        if isinstance(source, bytes):
            self.stream = io.BytesIO(source)
        elif isinstance(source, str):
            if not os.path.exists(source):
                raise FileNotFoundError(f"STTM file not found at: {source}")
            self.stream = source
        else:
            self.stream = source

    def extract(self) -> Dict[str, Any]:
        wb = openpyxl.load_workbook(self.stream, data_only=True)
        dimension_mappings = []
        fact_mappings = []

        # 1. Parse Dimension Sheet
        if "Dimension" in wb.sheetnames:
            ws = wb["Dimension"]
            for row in ws.iter_rows(min_row=3, values_only=True):
                if any(row) and len(row) > 4 and row[2]: # target table name
                    dimension_mappings.append(self._parse_row(row, "DIMENSION"))

        # 2. Parse Fact Sheet
        if "Fact" in wb.sheetnames:
            ws = wb["Fact"]
            for row in ws.iter_rows(min_row=3, values_only=True):
                if any(row) and len(row) > 4 and row[2]: # target table name
                    fact_mappings.append(self._parse_row(row, "FACT"))

        all_mappings = dimension_mappings + fact_mappings

        return {
            "file_name": self.filename,
            "total_mappings_count": len(all_mappings),
            "dimension_mappings_count": len(dimension_mappings),
            "fact_mappings_count": len(fact_mappings),
            "dimension_mappings": dimension_mappings,
            "fact_mappings": fact_mappings,
            "all_mappings": all_mappings
        }

    def _parse_row(self, row: tuple, mapping_type: str) -> Dict[str, Any]:
        def get_val(idx: int) -> str:
            if idx < len(row) and row[idx] is not None:
                return str(row[idx]).strip()
            return ""

        return {
            "mapping_type": mapping_type,
            "target_database": get_val(0),
            "target_schema": get_val(1),
            "target_table": get_val(2),
            "key_type": get_val(3),
            "target_column": get_val(4),
            "data_type": get_val(5),
            "null_allowed": get_val(6),
            "description": get_val(7),
            "transformation": get_val(8),
            "source_database": get_val(9),
            "source_table": get_val(10),
            "source_column": get_val(11)
        }
