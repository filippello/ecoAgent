# -*- coding: utf-8 -*-
"""
Dedicated logger for tracing LLM analyses
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any


class LLMAnalysisLogger:
    """Logger to save detailed LLM analyses"""

    def __init__(self, log_dir: str = "logs/llm_analyses"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def log_image_analysis(
        self,
        photo_path: str,
        raw_response: str,
        parsed_analysis: Dict[str, Any],
        task_description: str
    ):
        """
        Saves LLM image analysis

        Args:
            photo_path: Path of analyzed photo
            raw_response: Complete LLM response
            parsed_analysis: Parsed analysis (dict from WasteAnalysis)
            task_description: Task description
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": "image_analysis",
            "photo_path": photo_path,
            "task_description": task_description,
            "llm_raw_response": raw_response,
            "parsed_analysis": parsed_analysis,
        }

        self._write_log_entry(log_entry)

    def log_pricing_calculation(
        self,
        photo_quotes: list,
        total_people: int,
        total_time: float,
        total_labor: float,
        total_materials: float,
        total_price: float
    ):
        """
        Saves professional quote calculation

        Args:
            photo_quotes: List of PhotoQuote (as dicts)
            total_people: Total people
            total_time: Total time in hours
            total_labor: Total labor cost
            total_materials: Total materials cost
            total_price: Total price
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": "pricing_calculation",
            "photo_quotes": photo_quotes,
            "totals": {
                "people": total_people,
                "time_hours": total_time,
                "labor_cost": total_labor,
                "materials_cost": total_materials,
                "total_price": total_price
            }
        }

        self._write_log_entry(log_entry)

    def _write_log_entry(self, entry: Dict[str, Any]):
        """Writes entry to daily log file"""
        # File per day
        log_file = self.log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.jsonl"

        # Write JSONL line
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# Global instance
_llm_logger = None

def get_llm_logger() -> LLMAnalysisLogger:
    """Gets singleton instance of LLM logger"""
    global _llm_logger
    if _llm_logger is None:
        _llm_logger = LLMAnalysisLogger()
    return _llm_logger
