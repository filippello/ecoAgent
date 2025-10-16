# -*- coding: utf-8 -*-
"""
Service to communicate with external API
"""
import aiohttp
import uuid
from typing import Optional
import sys
from pathlib import Path

# Add project root directory to path
project_root = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.src.models.task import (
    Task,
    ConfirmationResponse,
    CrowdfundingPayload,
    CrowdfundingData,
    TaskSpecifics,
    DetailedPriceQuote,
    Location
)
from config import config


class ExternalAPIService:
    """Service to confirm tasks with external API"""

    def __init__(self, api_url: str = None, api_key: str = None):
        self.api_url = api_url or config.EXTERNAL_API_URL
        self.api_key = api_key or config.EXTERNAL_API_KEY

    async def confirm_task(
        self,
        task: Task,
        detailed_quote: DetailedPriceQuote,
        location: Location
    ) -> ConfirmationResponse:
        """
        Sends confirmed task to external API

        Args:
            task: Task to confirm
            detailed_quote: Detailed professional quote
            location: GPS location

        Returns:
            ConfirmationResponse with confirmation result
        """
        # Build crowdfunding payload
        payload = self._build_crowdfunding_payload(task, detailed_quote, location)

        # Real call to Next.js API
        return await self._real_confirm_task(task, payload)

    def _build_crowdfunding_payload(
        self,
        task: Task,
        detailed_quote: DetailedPriceQuote,
        location: Location
    ) -> CrowdfundingPayload:
        """
        Builds complete crowdfunding payload

        Args:
            task: Base task
            detailed_quote: Professional quote
            location: GPS location

        Returns:
            Complete CrowdfundingPayload
        """
        # Extract predominant waste types (top 3 by quantity)
        total_waste = {}
        for analysis in task.waste_analyses or []:
            for waste_type, count in analysis.waste_counts.items():
                total_waste[waste_type] = total_waste.get(waste_type, 0) + count

        predominant_types = sorted(
            total_waste.items(), key=lambda x: x[1], reverse=True
        )[:3]
        predominant_waste = [
            waste_type.replace("_", " ").title() for waste_type, _ in predominant_types if _ > 0
        ]

        # Determine predominant risk level
        risk_levels = [a.risk_level for a in task.waste_analyses or []]
        if "alto" in risk_levels:
            risk_summary = "High Risk - Requires special protection equipment (biological/sharp waste)"
        elif "medio" in risk_levels:
            risk_summary = "Medium Risk - Requires caution (broken glass, sharp metals)"
        else:
            risk_summary = "Low Risk - Common trash without special hazards"

        # Generate enriched general description
        volume_total = sum(a.estimated_volume_m3 for a in task.waste_analyses or [])
        general_description = (
            f"{task.description}. Approximately {volume_total:.2f} m³ of waste identified "
            f"distributed across {len(task.photo_urls)} areas of 3m² each. "
            f"Predominant types: {', '.join(predominant_waste) if predominant_waste else 'Various waste'}."
        )

        # Generate detailed description (markdown)
        detailed_description = self._generate_detailed_description(
            task, detailed_quote, predominant_waste, risk_summary
        )

        # Mock geographic location (TODO: real geocoding)
        geographic_location = "Buenos Aires, Argentina"  # MOCK

        # Build CrowdfundingData
        crowdfunding_data = CrowdfundingData(
            general_description=general_description,
            detailed_description=detailed_description,
            geographic_location=geographic_location,
            predominant_waste_types=predominant_waste,
            risk_summary=risk_summary
        )

        # Calculate needed materials
        materials_needed = {
            "bolsas_residuos_50L": int(volume_total / 0.05),  # ~50L per bag
            "guantes_trabajo": detailed_quote.total_people,
            "escobas": max(1, detailed_quote.total_people // 2),
            "palas": max(1, detailed_quote.total_people // 2),
        }

        # Convert PhotoQuote to dicts with location and materials per photo
        photo_breakdown = []
        for i, q in enumerate(detailed_quote.photo_quotes):
            analysis = task.waste_analyses[i] if i < len(task.waste_analyses) else None
            photo_data = {
                "photo_number": q.photo_number,
                "volume_m3": q.volume_m3,
                "estimated_time_hours": q.estimated_time_hours,
                "risk_level": q.risk_level,
                "risk_factor": q.risk_factor,
                "adjusted_time_hours": q.adjusted_time_hours,
                "people": q.people,
                "labor_cost": q.labor_cost,
                "materials_cost": q.materials_cost,
                "materials_breakdown": q.materials_breakdown,  # Specific materials for this photo
                "subtotal": q.subtotal,
                "location": {
                    "latitude": analysis.location.latitude,
                    "longitude": analysis.location.longitude,
                } if analysis and analysis.location else None
            }
            photo_breakdown.append(photo_data)

        # Build TaskSpecifics
        task_specifics = TaskSpecifics(
            materials_needed=materials_needed,
            estimated_time_hours=detailed_quote.total_time_hours,
            people_required=detailed_quote.total_people,
            labor_cost=detailed_quote.total_labor_cost,
            materials_cost=detailed_quote.total_materials_cost,
            photo_breakdown=photo_breakdown
        )

        # Round total_cost to avoid decimals in blockchain transactions
        # DEMO NOTE: Smart contracts work better with whole numbers (e.g., $51.04 → $51)
        rounded_total = round(detailed_quote.total_price)

        # Build complete payload
        return CrowdfundingPayload(
            task_id=task.task_id,
            user_id=task.user_id,
            crowdfunding_data=crowdfunding_data,
            task_specifics=task_specifics,
            total_cost=rounded_total,  # Rounded for blockchain compatibility
            photos=task.photo_urls,
            location_gps=location,
            target_amount=rounded_total,  # target_amount = total_cost (rounded)
            receiver_address=config.RECEIVER_WALLET_ADDRESS,
            created_at=task.created_at
        )

    def _generate_detailed_description(
        self,
        task: Task,
        detailed_quote: DetailedPriceQuote,
        predominant_waste: list,
        risk_summary: str
    ) -> str:
        """Generates detailed markdown description"""
        return f"""## 📋 Task Description

{task.description}

## 🗑️ Waste Analysis

- **Areas analyzed**: {len(task.photo_urls)} zones of 3m² each
- **Total estimated volume**: {sum(a.estimated_volume_m3 for a in task.waste_analyses or []):.2f} m³
- **Predominant types**: {', '.join(predominant_waste) if predominant_waste else 'Various waste'}

## ⚠️ Risk Level

{risk_summary}

## 👷 Required Resources

- **People**: {detailed_quote.total_people}
- **Estimated time**: {detailed_quote.total_time_hours:.1f} hours
- **Parallel work**: Yes (1 person per 3m² area)

## 💰 Cost Breakdown

- **Labor**: ${detailed_quote.total_labor_cost:.2f}
- **Materials**: ${detailed_quote.total_materials_cost:.2f}
- **TOTAL**: ${detailed_quote.total_price:.2f}
"""

    async def _mock_confirm_task(
        self, task: Task, payload: CrowdfundingPayload
    ) -> ConfirmationResponse:
        """
        Mock task confirmation
        Simulates successful external API call
        """
        # Simulate network delay
        import asyncio
        await asyncio.sleep(0.5)

        # Generate confirmation code
        confirmation_code = f"ECO-{uuid.uuid4().hex[:8].upper()}"

        # Log complete payload for debugging
        import json
        payload_dict = payload.model_dump()

        print(f"\n{'='*80}")
        print(f"📤 PAYLOAD COMPLETO ENVIADO A API EXTERNA")
        print(f"{'='*80}")
        print(json.dumps(payload_dict, indent=2, ensure_ascii=False, default=str))
        print(f"{'='*80}\n")

        return ConfirmationResponse(
            success=True,
            task_id=task.task_id,
            message=f"Task confirmed successfully. Our team will contact you soon.",
            confirmation_code=confirmation_code,
        )

    async def _real_confirm_task(
        self, task: Task, payload: CrowdfundingPayload
    ) -> ConfirmationResponse:
        """
        Real implementation of task confirmation with Next.js API
        """
        headers = {
            "Content-Type": "application/json",
        }

        # Convert payload to dict and serialize datetime to ISO string
        payload_dict = payload.model_dump()
        if isinstance(payload_dict.get("created_at"), str):
            pass  # Already string
        else:
            payload_dict["created_at"] = payload.created_at.isoformat()

        # Clean detailed_description: remove problematic characters for JSON
        # Replace newlines and ensure proper escaping
        if "crowdfunding_data" in payload_dict and "detailed_description" in payload_dict["crowdfunding_data"]:
            desc = payload_dict["crowdfunding_data"]["detailed_description"]
            # Normalize line breaks and escape properly
            desc = desc.replace("\r\n", "\n").replace("\r", "\n")
            payload_dict["crowdfunding_data"]["detailed_description"] = desc

        # Log payload for debugging
        import json
        from utils.logger import get_logger
        logger = get_logger(__name__)

        logger.info(
            "sending_payload_to_api",
            url=self.api_url,
            task_id=task.task_id,
            payload_preview=json.dumps(payload_dict, default=str, ensure_ascii=False)[:500]
        )

        async with aiohttp.ClientSession() as session:
            try:
                # 60 second timeout because it deploys blockchain contract
                timeout = aiohttp.ClientTimeout(total=60)

                async with session.post(
                    self.api_url,
                    json=payload_dict,
                    headers=headers,
                    timeout=timeout
                ) as response:
                    response.raise_for_status()
                    data = await response.json()

                    # Successful response from Next.js API
                    # Format: { ok: true, txHash: "0x...", contractAddress: "0x..." }
                    tx_hash = data.get("txHash")
                    contract_address = data.get("contractAddress")

                    confirmation_code = f"ECO-{task.task_id[:8].upper()}"

                    logger.info(
                        "api_response_success",
                        task_id=task.task_id,
                        tx_hash=tx_hash,
                        contract_address=contract_address
                    )

                    return ConfirmationResponse(
                        success=True,
                        task_id=task.task_id,
                        message="Task confirmed successfully. Crowdfunding contract deployed.",
                        confirmation_code=confirmation_code,
                        tx_hash=tx_hash,
                        contract_address=contract_address,
                    )

            except aiohttp.ClientError as e:
                logger.error(
                    "api_request_failed",
                    task_id=task.task_id,
                    error=str(e),
                    url=self.api_url
                )

                return ConfirmationResponse(
                    success=False,
                    task_id=task.task_id,
                    message=f"Error confirming task: {str(e)}",
                    confirmation_code=None,
                    tx_hash=None,
                    contract_address=None,
                )
            except Exception as e:
                logger.error(
                    "unexpected_error",
                    task_id=task.task_id,
                    error=str(e)
                )

                return ConfirmationResponse(
                    success=False,
                    task_id=task.task_id,
                    message=f"Unexpected error: {str(e)}",
                    confirmation_code=None,
                    tx_hash=None,
                    contract_address=None,
                )
