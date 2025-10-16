# -*- coding: utf-8 -*-
"""
Service for estimating hours and people using LangChain
"""
from typing import Dict
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.output_parsers import PydanticOutputParser
import sys
from pathlib import Path

# Add project root directory to path
project_root = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.src.models.task import TaskEstimation
from config import config


class EstimationService:
    """Service to estimate hours and people needed for a task"""

    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4",
            api_key=config.OPENAI_API_KEY,
            temperature=0.3,  # Low temperature for more consistent estimates
        )
        self.parser = PydanticOutputParser(pydantic_object=TaskEstimation)

    async def estimate_task(
        self,
        task_description: str,
        image_analysis: Dict,
        location_info: Dict = None,
    ) -> TaskEstimation:
        """
        Estimates hours and people needed to complete a task

        Args:
            task_description: Task description
            image_analysis: Result of image analysis
            location_info: Optional location information

        Returns:
            TaskEstimation with hours, people and confidence of estimate
        """
        # Build prompt
        prompt = self._build_estimation_prompt()

        # Prepare input
        chain = prompt | self.llm | self.parser

        # Execute chain
        result = await chain.ainvoke({
            "task_description": task_description,
            "image_analysis": self._format_image_analysis(image_analysis),
            "location_info": self._format_location_info(location_info),
            "format_instructions": self.parser.get_format_instructions(),
        })

        return result

    def _build_estimation_prompt(self) -> ChatPromptTemplate:
        """Builds prompt template for estimation"""
        template = """
You are an expert in planning and estimating ecological tasks.

**User's task description:**
{task_description}

**Image analysis:**
{image_analysis}

**Location information:**
{location_info}

Your task is to estimate:
1. **Total hours needed**: Amount of man-hours needed to complete the work
2. **Number of people**: Optimal number of people to perform the work efficiently
3. **Confidence level**: How confident you are in your estimate (0.0 to 1.0)
4. **Reasoning**: Brief explanation of how you arrived at this estimate

Consider the following factors:
- Task difficulty (from image analysis)
- Area to cover
- Materials and equipment needed
- Special conditions that may slow down work
- Setup and cleanup time
- Necessary breaks for work team

IMPORTANT:
- If you need more than 1 person, total hours are distributed among people
- For example: 8 total hours with 2 people = 4 hours of chronological work
- Be conservative: better to slightly overestimate than underestimate
- Number of people should be practical (generally between 1 and 5)

{format_instructions}

Respond only with the requested JSON.
"""
        return ChatPromptTemplate.from_template(template)

    def _format_image_analysis(self, analysis: Dict) -> str:
        """Formats image analysis for prompt"""
        if not analysis:
            return "No image analysis available"

        return f"""
- Task type: {analysis.get('task_type', 'Unknown')}
- Approximate area: {analysis.get('area_sqm', 'Not specified')} m²
- Difficulty: {analysis.get('difficulty', 'Medium')}
- Materials needed: {', '.join(analysis.get('materials', []))}
- Special conditions: {', '.join(analysis.get('special_conditions', ['None']))}
- Work volume: {analysis.get('work_volume', 'Not specified')}
"""

    def _format_location_info(self, location: Dict) -> str:
        """Formats location information for prompt"""
        if not location:
            return "No specific location information"

        info = []
        if location.get('address'):
            info.append(f"Address: {location['address']}")
        if location.get('latitude') and location.get('longitude'):
            info.append(f"Coordinates: {location['latitude']}, {location['longitude']}")

        return "\n".join(info) if info else "Location provided without additional details"
