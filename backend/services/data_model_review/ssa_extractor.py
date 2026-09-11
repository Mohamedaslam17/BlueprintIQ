import os
import io
import openpyxl
from typing import Dict, List, Any, Optional, Union, BinaryIO

class SSAExtractor:
    """
    Extracts structured source system metadata from SSA.xlsx.
    Parses Table specifications, Keys, Dimensions, Metrics, SCD rules, Granularity, and Row counts.
    Supports file paths, raw bytes, and file-like stream objects.
    """

    def __init__(self, source: Union[str, bytes, io.BytesIO, BinaryIO], filename: Optional[str] = None):
        self.source = source
        self.filename = filename or (os.path.basename(source) if isinstance(source, str) else "SSA.xlsx")
        
        if isinstance(source, bytes):
            self.stream = io.BytesIO(source)
        elif isinstance(source, str):
            if not os.path.exists(source):
                raise FileNotFoundError(f"SSA file not found at: {source}")
            self.stream = source
        else:
            self.stream = source

    def extract(self) -> Dict[str, Any]:
        wb = openpyxl.load_workbook(self.stream, data_only=True)
        tables = []

        if "SSA" in wb.sheetnames:
            ws = wb["SSA"]
            headers = [cell.value for cell in ws[2]]
            for row in ws.iter_rows(min_row=3, values_only=True):
                if any(row) and row[1]: # table name is in col 2
                    row_dict = {}
                    for h, val in zip(headers, row):
                        if h:
                            row_dict[str(h).strip()] = str(val).strip() if val is not None else ""
                    
                    # Parse attributes into structured list
                    raw_attrs = row_dict.get("Associated Attributes", "")
                    attrs_list = [a.strip() for a in raw_attrs.split(",") if a.strip()] if raw_attrs else []
                    
                    table_meta = {
                        "s_no": row_dict.get("S.NO", ""),
                        "table_name": row_dict.get("Table Name", ""),
                        "table_description": row_dict.get("Table Description", ""),
                        "table_type": row_dict.get("Table Type", "TRANSACTION" if "Sales" in row_dict.get("Table Name", "") or "Inward" in row_dict.get("Table Name", "") or "CCD" in row_dict.get("Table Name", "") else "MASTER"),
                        "primary_key": row_dict.get("Primary Key", ""),
                        "foreign_key": row_dict.get("Foreign Key", ""),
                        "unique_key": row_dict.get("Unique Key", ""),
                        "key_dimensions": row_dict.get("Key Dimensions", ""),
                        "key_metrics": row_dict.get("Key Metrics", ""),
                        "is_history": row_dict.get("Is History", ""),
                        "scd1_column": row_dict.get("SCD1 Column", ""),
                        "scd2_column": row_dict.get("SCD2 Column", ""),
                        "scd3_column": row_dict.get("SCD3 Column", ""),
                        "hierarchy": row_dict.get("Hierarchy", ""),
                        "delta_data_column": row_dict.get("Delta Data Column", ""),
                        "associated_attributes": attrs_list,
                        "duplicates": row_dict.get("Duplicates", "No Duplicates"),
                        "total_row_count": row_dict.get("Total Row Count", "0"),
                        "table_granularity": row_dict.get("Table Granularity", "")
                    }
                    tables.append(table_meta)

        return {
            "file_name": self.filename,
            "tables_count": len(tables),
            "tables": tables
        }
