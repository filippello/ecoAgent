# -*- coding: utf-8 -*-
"""
Pricing calculation service
"""
import sys
from pathlib import Path

# Add project root directory to path
project_root = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from typing import List
from backend.src.models.task import (
    TaskEstimation,
    PriceQuote,
    TotalWasteEstimation,
    WasteAnalysis,
    PhotoQuote,
    DetailedPriceQuote
)
from config import config
from services.pricing_constants import (
    TIME_PER_TYPE,
    MATERIALS_COST_PER_M3,
    RISK_FACTORS,
    HOURLY_RATE_PER_PERSON,
    MINIMUM_TIME
)
from utils.logger import get_logger
from utils.llm_analysis_logger import get_llm_logger

logger = get_logger(__name__)
llm_logger = get_llm_logger()


class PricingService:
    """Service to calculate prices based on estimates"""

    def __init__(self, hourly_rate: float = None, price_per_m3: float = None):
        self.hourly_rate = hourly_rate or config.HOURLY_RATE
        self.price_per_m3 = price_per_m3 or config.PRICE_PER_CUBIC_METER

    def calculate_quote(self, estimation: TaskEstimation) -> PriceQuote:
        """
        Calculates price quote based on estimate

        Args:
            estimation: Task estimation (hours and people)

        Returns:
            PriceQuote with price breakdown
        """
        # Calculate total price
        total_hours = estimation.hours
        people_count = estimation.people
        total_price = total_hours * self.hourly_rate

        # Generate detailed breakdown
        breakdown = self._generate_breakdown(
            total_hours, people_count, self.hourly_rate, total_price
        )

        return PriceQuote(
            estimated_hours=total_hours,
            people_count=people_count,
            hourly_rate=self.hourly_rate,
            total_price=total_price,
            breakdown=breakdown,
        )

    def _generate_breakdown(
        self, hours: float, people: int, rate: float, total: float
    ) -> str:
        """Generates detailed price breakdown"""
        hours_per_person = hours / people if people > 0 else hours

        breakdown_parts = [
            f"📊 **Quote Breakdown**",
            f"",
            f"👥 People needed: {people}",
            f"⏱️ Total hours: {hours:.1f} hrs",
            f"⏰ Hours per person: {hours_per_person:.1f} hrs",
            f"💵 Hourly rate: ${rate:.2f}",
            f"",
            f"💰 **TOTAL: ${total:.2f}**",
        ]

        return "\n".join(breakdown_parts)

    def calculate_quote_from_volume(self, waste_estimation: TotalWasteEstimation) -> PriceQuote:
        """
        Calculates price quote based on waste volume

        Args:
            waste_estimation: Total waste estimation

        Returns:
            PriceQuote with price breakdown
        """
        # Calculate total price based on volume
        total_volume = waste_estimation.total_volume_m3
        total_price = total_volume * self.price_per_m3

        # Estimate people needed based on volume
        # Approximate rule: 1 person can handle ~2m³ per day
        people_count = max(1, int(total_volume / 2) + 1)

        # Estimate hours based on volume
        # Approximate rule: ~0.5 hours per m³ with estimated team
        estimated_hours = total_volume * 0.5

        # Generate detailed breakdown
        breakdown = self._generate_volume_breakdown(
            total_volume, people_count, self.price_per_m3, total_price, waste_estimation
        )

        return PriceQuote(
            estimated_hours=estimated_hours,
            people_count=people_count,
            hourly_rate=self.price_per_m3,  # Using this field to store price per m³
            total_price=total_price,
            breakdown=breakdown,
        )

    def _generate_volume_breakdown(
        self,
        volume: float,
        people: int,
        rate_per_m3: float,
        total: float,
        waste_estimation: TotalWasteEstimation
    ) -> str:
        """Generates detailed price breakdown based on volume"""

        # Format waste count
        waste_summary = []
        for waste_type, count in waste_estimation.total_waste_counts.items():
            if count > 0:
                clean_type = waste_type.replace('_', ' ').title()
                waste_summary.append(f"  • {clean_type}: {count}")

        waste_text = "\n".join(waste_summary) if waste_summary else "  • Mixed waste"

        breakdown_parts = [
            "📊 **Quote Breakdown**",
            "",
            f"📸 Photos analyzed: {waste_estimation.total_photos}",
            f"📏 Area analyzed: {waste_estimation.total_area_analyzed_sqm:.1f} m²",
            f"📦 Total waste volume: {volume:.2f} m³",
            f"📈 Average coverage: {waste_estimation.average_coverage_pct:.1f}%",
            "",
            "🗑️ **Waste detected:**",
            waste_text,
            "",
            f"👥 Recommended people: {people}",
            f"💵 Rate per m³: ${rate_per_m3:.2f}",
            "",
            f"💰 **TOTAL: ${total:.2f}**",
        ]

        return "\n".join(breakdown_parts)

    def update_hourly_rate(self, new_rate: float):
        """Updates hourly rate"""
        if new_rate <= 0:
            raise ValueError("Hourly rate must be greater than 0")
        self.hourly_rate = new_rate

    def update_price_per_m3(self, new_rate: float):
        """Updates price per cubic meter"""
        if new_rate <= 0:
            raise ValueError("Price per m³ must be greater than 0")
        self.price_per_m3 = new_rate

    def calculate_professional_quote(
        self, waste_analyses: List[WasteAnalysis]
    ) -> DetailedPriceQuote:
        """
        Calculates professional quote based on individual photo analyses

        Logic:
        - 1 photo = 1 person (3m² each)
        - Time calculated according to waste types and volume
        - Risk factor applied to time
        - Parallel work: total time = MAX(individual times)

        Args:
            waste_analyses: List of analyses for each photo

        Returns:
            DetailedPriceQuote with complete breakdown
        """
        photo_quotes = []

        for i, analysis in enumerate(waste_analyses, 1):
            # Calculate base time according to waste types
            base_time = self._calculate_time_for_waste_types(
                analysis.waste_counts, analysis.estimated_volume_m3
            )

            # Apply risk factor
            risk_factor = RISK_FACTORS.get(analysis.risk_level, 1.0)
            adjusted_time = max(base_time * risk_factor, MINIMUM_TIME)

            # Calculate materials needed for this photo
            materials_breakdown = self._calculate_materials_for_photo(
                analysis.estimated_volume_m3
            )

            # Calculate costs
            labor_cost = adjusted_time * HOURLY_RATE_PER_PERSON
            materials_cost = analysis.estimated_volume_m3 * MATERIALS_COST_PER_M3
            subtotal = labor_cost + materials_cost

            # Create quote for this photo
            photo_quote = PhotoQuote(
                photo_number=i,
                volume_m3=analysis.estimated_volume_m3,
                estimated_time_hours=base_time,
                risk_level=analysis.risk_level,
                risk_factor=risk_factor,
                adjusted_time_hours=adjusted_time,
                people=1,
                labor_cost=labor_cost,
                materials_cost=materials_cost,
                materials_breakdown=materials_breakdown,
                subtotal=subtotal
            )
            photo_quotes.append(photo_quote)

        # Calculate totals
        total_people = len(photo_quotes)
        # Parallel work: time = maximum
        total_time = max((q.adjusted_time_hours for q in photo_quotes), default=0)
        total_labor = sum(q.labor_cost for q in photo_quotes)
        total_materials = sum(q.materials_cost for q in photo_quotes)
        total_price = total_labor + total_materials

        # Generate detailed breakdown
        breakdown = self._generate_professional_breakdown(
            photo_quotes, total_people, total_time, total_labor, total_materials, total_price
        )

        detailed_quote = DetailedPriceQuote(
            photo_quotes=photo_quotes,
            total_people=total_people,
            total_time_hours=total_time,
            total_labor_cost=total_labor,
            total_materials_cost=total_materials,
            total_price=total_price,
            breakdown=breakdown
        )

        # Logging of quote calculation
        if config.LLM_DEBUG_MODE:
            # Log to console (structlog)
            logger.info(
                "pricing_calculation",
                total_people=total_people,
                total_time_hours=total_time,
                total_labor_cost=total_labor,
                total_materials_cost=total_materials,
                total_price=total_price,
                num_photos=len(photo_quotes)
            )

            # Log to file (detailed)
            llm_logger.log_pricing_calculation(
                photo_quotes=[{
                    "photo_number": q.photo_number,
                    "volume_m3": q.volume_m3,
                    "estimated_time_hours": q.estimated_time_hours,
                    "risk_level": q.risk_level,
                    "risk_factor": q.risk_factor,
                    "adjusted_time_hours": q.adjusted_time_hours,
                    "people": q.people,
                    "labor_cost": q.labor_cost,
                    "materials_cost": q.materials_cost,
                    "subtotal": q.subtotal
                } for q in photo_quotes],
                total_people=total_people,
                total_time=total_time,
                total_labor=total_labor,
                total_materials=total_materials,
                total_price=total_price
            )

        return detailed_quote

    def _calculate_time_for_waste_types(
        self, waste_counts: dict, volume_m3: float
    ) -> float:
        """
        Calculates estimated time based on waste types

        Args:
            waste_counts: Dictionary with count by type
            volume_m3: Total volume in m³

        Returns:
            Estimated time in hours
        """
        # Calculate proportion of each type based on count
        total_items = sum(waste_counts.values())
        if total_items == 0:
            # If no count, use average time
            return volume_m3 * 0.5

        # Calculate weighted time by type
        weighted_time = 0.0
        for waste_type, count in waste_counts.items():
            if count > 0:
                proportion = count / total_items
                time_per_m3 = TIME_PER_TYPE.get(waste_type, 0.5)
                weighted_time += proportion * time_per_m3

        # Total time = weighted time × volume
        return weighted_time * volume_m3

    def _calculate_materials_for_photo(self, volume_m3: float) -> dict:
        """
        Calculates materials needed for individual photo (3m²)

        Args:
            volume_m3: Waste volume in this photo

        Returns:
            Dict with materials needed for this photo
        """
        return {
            "bolsas_residuos_50L": max(1, int(volume_m3 / 0.05)),  # ~50L per bag, minimum 1
            "guantes_trabajo": 1,  # 1 person = 1 pair of gloves
            "escoba": 1 if volume_m3 > 0.2 else 0,  # Broom if significant volume
            "pala": 1 if volume_m3 > 0.3 else 0,  # Shovel for larger volumes
        }

    def _generate_professional_breakdown(
        self,
        photo_quotes: List[PhotoQuote],
        total_people: int,
        total_time: float,
        total_labor: float,
        total_materials: float,
        total_price: float
    ) -> str:
        """Generates detailed professional breakdown"""
        lines = ["📊 **DETAILED QUOTE**", ""]

        # Detail per photo
        for quote in photo_quotes:
            risk_emoji = {"bajo": "✅", "medio": "⚠️", "alto": "🔴"}
            emoji = risk_emoji.get(quote.risk_level, "")

            lines.append(f"📸 **Photo {quote.photo_number}** (3m²):")
            lines.append(f"  • Volume: {quote.volume_m3:.2f}m³")
            lines.append(f"  • Risk: {quote.risk_level.title()} {emoji} (×{quote.risk_factor})")
            lines.append(f"  • Time: {quote.adjusted_time_hours:.2f}hrs | 1 person")
            lines.append(f"  • Labor: ${quote.labor_cost:.2f}")
            lines.append(f"  • Materials: ${quote.materials_cost:.2f}")
            lines.append(f"  • Subtotal: ${quote.subtotal:.2f}")
            lines.append("")

        # Separator
        lines.append("─" * 40)
        lines.append("")

        # Totals
        lines.append("📋 **TOTALS:**")
        lines.append(f"👥 Personnel: {total_people} person(s) (parallel work)")
        lines.append(f"⏱️ Estimated time: {total_time:.2f}hrs (maximum)")
        lines.append(f"💼 Labor: ${total_labor:.2f}")
        lines.append(f"🧰 Materials: ${total_materials:.2f}")
        lines.append("")

        # Round total for blockchain display (DEMO)
        rounded_total = round(total_price)
        lines.append(f"💰 **TOTAL: ${rounded_total}** (rounded for blockchain)")

        return "\n".join(lines)
