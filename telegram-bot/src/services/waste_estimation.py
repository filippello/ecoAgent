# -*- coding: utf-8 -*-
"""
Service to aggregate waste analysis from multiple photos
"""
from typing import List
import sys
from pathlib import Path

# Add project root directory to path
project_root = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.src.models.task import WasteAnalysis, TotalWasteEstimation


class WasteEstimationService:
    """Service to aggregate waste analysis from multiple photos"""

    def aggregate_waste_analysis(self, analyses: List[WasteAnalysis]) -> TotalWasteEstimation:
        """
        Aggregates all photo analyses into a total estimation

        Args:
            analyses: List of WasteAnalysis from each photo

        Returns:
            TotalWasteEstimation with aggregated totals
        """
        if not analyses:
            raise ValueError("No analyses to aggregate")

        # Calculate totals
        total_photos = len(analyses)
        total_area = sum(a.area_sqm for a in analyses)
        total_volume = sum(a.estimated_volume_m3 for a in analyses)
        avg_coverage = sum(a.coverage_percentage for a in analyses) / total_photos

        # Aggregate waste counts
        total_waste_counts = {
            "bolsas_plasticas": 0,
            "botellas": 0,
            "latas": 0,
            "papeles_carton": 0,
            "escombros": 0,
            "trapos": 0,
            "otros": 0
        }

        for analysis in analyses:
            for waste_type, count in analysis.waste_counts.items():
                if waste_type in total_waste_counts:
                    total_waste_counts[waste_type] += count

        # Collect breakdown per area
        volume_breakdown = []
        for i, analysis in enumerate(analyses):
            volume_breakdown.append({
                f"foto_{i+1}": analysis.estimated_volume_m3,
                "zonas": analysis.area_division
            })

        # Generate reasoning
        reasoning = self._generate_reasoning(
            total_photos, total_volume, avg_coverage, total_waste_counts
        )

        return TotalWasteEstimation(
            total_photos=total_photos,
            total_area_analyzed_sqm=total_area,
            total_volume_m3=total_volume,
            average_coverage_pct=avg_coverage,
            volume_breakdown_by_area=volume_breakdown,
            total_waste_counts=total_waste_counts,
            reasoning=reasoning
        )

    def _generate_reasoning(
        self,
        photos: int,
        volume: float,
        avg_coverage: float,
        waste_counts: dict
    ) -> str:
        """Generates a summary of the total analysis"""

        # Find most common types
        top_wastes = sorted(
            waste_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:3]

        top_wastes_str = ", ".join([f"{count} {tipo.replace('_', ' ')}" for tipo, count in top_wastes if count > 0])

        return (
            f"Analysis of {photos} photo(s): Total volume of {volume:.2f}m³ of waste detected "
            f"with average coverage of {avg_coverage:.1f}%. "
            f"Most frequent waste types: {top_wastes_str if top_wastes_str else 'various types of waste'}."
        )
