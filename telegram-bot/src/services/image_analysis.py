# -*- coding: utf-8 -*-
"""
Image analysis service using ChatGPT Vision
"""
from typing import List
import base64
import json
import sys
from pathlib import Path

# Add project root directory to path
project_root = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage

from config import config
from backend.src.models.task import WasteAnalysis
from utils.logger import get_logger
from utils.llm_analysis_logger import get_llm_logger

logger = get_logger(__name__)
llm_logger = get_llm_logger()


class ImageAnalysisService:
    """Service for analyzing ecological task images"""

    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4o",
            api_key=config.OPENAI_API_KEY,
            max_tokens=1500,
            timeout=60,  # Increase timeout to 60 seconds for image analysis
            request_timeout=60,  # Request timeout
        )

    async def analyze_single_image(
        self, image_path: str, task_description: str, location = None
    ) -> WasteAnalysis:
        """
        Analyzes ONE individual image and returns detailed waste analysis

        Args:
            image_path: Path to the image
            task_description: Task description provided by the user

        Returns:
            WasteAnalysis with detailed waste analysis
        """
        # Encode image in base64
        with open(image_path, "rb") as image_file:
            encoded_image = base64.b64encode(image_file.read()).decode("utf-8")

        # Build prompt for analysis as environmental inspector
        prompt = self._build_waste_analysis_prompt(task_description)

        # Build message content with image
        content = [
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{encoded_image}"
                }
            }
        ]

        # Call ChatGPT Vision
        message = HumanMessage(content=content)
        response = await self.llm.ainvoke([message])

        # Parse response to WasteAnalysis
        return self._parse_waste_analysis_response(
            response.content, image_path, task_description, location
        )

    def _build_waste_analysis_prompt(self, task_description: str) -> str:
        """Builds prompt as environmental inspector"""
        return f"""
You are an expert environmental inspector specialized in waste and debris assessment.

The user has described the task as: "{task_description}"

Analyze this photo and estimate considering only the first **3 meters of distance (depth)** from where the photo was taken, dividing it into 3 horizontal zones:

1. **Count** the following types of visible waste:
   - bolsas_plasticas (plastic bags)
   - botellas (bottles)
   - latas (cans)
   - papeles_carton (paper/cardboard)
   - escombros (debris/rubble)
   - trapos (rags/cloths)
   - otros (others)

2. **Estimate the coverage %** of waste over visible ground (0-100%)

3. **Determine a volume proxy** based on waste quantity and height:
   - "bajo" (low): Scattered waste, thin layer
   - "medio" (medium): Accumulated waste, medium layer
   - "alto" (high): Very accumulated waste, high piles

4. **Calculate waste volume** in cubic meters (m³):
   - Consider the 3m² area and waste height/density
   - Approximate formula: area × average_height × density_factor

5. **Divide the area into 3 zones** and assign estimated volume to each zone:
   - zona_1: volume in m³
   - zona_2: volume in m³
   - zona_3: volume in m³

6. **Assess risk level** for personnel:
   - "bajo" (low): Common waste (paper, cardboard, clean plastic, clothing)
   - "medio" (medium): Broken glass, sharp-edged cans, rusty metal
   - "alto" (high): Biological waste (decomposing food), sharps (needles, syringes), chemicals

Respond ONLY with a valid JSON with the following structure:
{{
  "photo_path": "placeholder",
  "area_sqm": 3.0,
  "waste_counts": {{
    "bolsas_plasticas": <number>,
    "botellas": <number>,
    "latas": <number>,
    "papeles_carton": <number>,
    "escombros": <number>,
    "trapos": <number>,
    "otros": <number>
  }},
  "coverage_percentage": <0-100>,
  "volume_proxy": "<bajo/medio/alto>",
  "estimated_volume_m3": <number>,
  "area_division": {{
    "zona_1": <number>,
    "zona_2": <number>,
    "zona_3": <number>
  }},
  "risk_level": "<bajo/medio/alto>"
}}

Be precise and conservative in your estimates.
"""

    def _parse_waste_analysis_response(
        self, response_text: str, photo_path: str, task_description: str, location = None
    ) -> WasteAnalysis:
        """
        Parses LLM response to WasteAnalysis

        Args:
            response_text: ChatGPT response
            photo_path: Path of analyzed photo
            task_description: Task description
            location: GPS location where photo was taken

        Returns:
            WasteAnalysis
        """
        try:
            # Try to parse JSON directly
            data = json.loads(response_text)
        except json.JSONDecodeError:
            # Fallback: extract JSON from text
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start != -1 and end > start:
                data = json.loads(response_text[start:end])
            else:
                # Fallback: default values
                data = {
                    "photo_path": photo_path,
                    "area_sqm": 3.0,
                    "waste_counts": {
                        "bolsas_plasticas": 0,
                        "botellas": 0,
                        "latas": 0,
                        "papeles_carton": 0,
                        "escombros": 0,
                        "trapos": 0,
                        "otros": 0
                    },
                    "coverage_percentage": 10.0,
                    "volume_proxy": "bajo",
                    "estimated_volume_m3": 0.1,
                    "area_division": {
                        "zona_1": 0.03,
                        "zona_2": 0.04,
                        "zona_3": 0.03
                    },
                    "risk_level": "bajo"
                }

        # Update photo_path and location with real ones
        data["photo_path"] = photo_path
        data["location"] = location

        # Create WasteAnalysis
        waste_analysis = WasteAnalysis(**data)

        # LLM analysis logging
        if config.LLM_DEBUG_MODE:
            # Log to console (structlog)
            logger.info(
                "llm_image_analysis",
                photo_path=photo_path,
                volume_m3=waste_analysis.estimated_volume_m3,
                risk_level=waste_analysis.risk_level,
                coverage_pct=waste_analysis.coverage_percentage,
                waste_counts=waste_analysis.waste_counts,
                response_preview=response_text[:200] + "..." if len(response_text) > 200 else response_text
            )

            # Log to file (detailed) - convert Location to dict
            parsed_analysis_dict = data.copy()
            if location:
                parsed_analysis_dict["location"] = {
                    "latitude": location.latitude,
                    "longitude": location.longitude,
                    "address": location.address if hasattr(location, 'address') else None
                }

            llm_logger.log_image_analysis(
                photo_path=photo_path,
                raw_response=response_text,
                parsed_analysis=parsed_analysis_dict,
                task_description=task_description
            )

        return waste_analysis
