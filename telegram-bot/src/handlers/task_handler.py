# -*- coding: utf-8 -*-
"""
Handler for task creation and confirmation flow
"""
import os
import uuid
import asyncio
from datetime import datetime
from typing import List
import sys
from pathlib import Path

# Add project root directory to path
project_root = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler

from backend.src.models.task import Task, Location
from services.image_analysis import ImageAnalysisService
from services.estimation import EstimationService
from services.pricing import PricingService
from services.external_api import ExternalAPIService
from services.waste_estimation import WasteEstimationService
from services.storage_service import StorageService
from utils.logger import get_logger

# Conversation states (must match bot.py)
WAITING_DESCRIPTION = 0
WAITING_PHOTO = 1
WAITING_LOCATION_FOR_PHOTO = 2
WAITING_MORE_PHOTOS = 3
WAITING_CONFIRMATION = 4

logger = get_logger(__name__)


class TaskHandler:
    """Handler to manage task flow"""

    def __init__(self):
        self.image_service = ImageAnalysisService()
        self.estimation_service = EstimationService()
        self.waste_estimation_service = WasteEstimationService()
        self.pricing_service = PricingService()
        self.api_service = ExternalAPIService()
        self.storage_service = StorageService()

    async def start_new_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Starts the process of creating a new task"""
        user = update.effective_user
        logger.info("new_task_started", user_id=user.id)

        # Initialize task context
        context.user_data["task_id"] = str(uuid.uuid4())
        context.user_data["photos"] = []  # Will contain Supabase URLs
        context.user_data["photo_locations"] = []
        context.user_data["local_photos"] = []  # Keep local paths temporarily

        await update.message.reply_text(
            "Perfect! Let's create a new task.\n\n"
            "First, describe what needs to be done. For example:\n"
            "- 'Clean up trash in the park'\n"
            "- 'Remove debris from the sidewalk'\n"
            "- 'Trim trees in the garden'"
        )

        return WAITING_DESCRIPTION

    async def receive_description(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ):
        """Receives task description"""
        description = update.message.text
        context.user_data["description"] = description

        logger.info(
            "task_description_received",
            task_id=context.user_data["task_id"],
            description=description,
        )

        await update.message.reply_text(
            f"Got it: '{description}'\n\n"
            "Now send me the first photo of the location."
        )

        return WAITING_PHOTO

    async def receive_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Receives a task photo and asks for its location"""
        photo = update.message.photo[-1]  # Highest resolution photo

        # Download photo with retry in case of timeout
        max_retries = 3
        for attempt in range(max_retries):
            try:
                photo_file = await photo.get_file()
                photo_path = f"/tmp/{context.user_data['task_id']}_{len(context.user_data['photos'])}.jpg"
                await photo_file.download_to_drive(photo_path)
                break
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(
                        "photo_download_retry",
                        attempt=attempt + 1,
                        error=str(e)
                    )
                    import asyncio
                    await asyncio.sleep(1)
                else:
                    logger.error("photo_download_failed", error=str(e))
                    await update.message.reply_text(
                        "❌ Error downloading photo. Please try sending it again."
                    )
                    return WAITING_PHOTO

        # Save photo temporarily (waiting for location)
        context.user_data["temp_photo"] = photo_path

        logger.info(
            "photo_received",
            task_id=context.user_data["task_id"],
            photo_number=len(context.user_data["photos"]) + 1,
        )

        await update.message.reply_text(
            f"✅ Photo received.\n\n"
            "Now, please share the **exact location** where you took this photo.\n"
            "Use the attach button 📎 → Location."
        )

        return WAITING_LOCATION_FOR_PHOTO

    async def receive_location(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ):
        """Receives location for current photo"""
        location = update.message.location

        # Associate location with temporary photo
        local_photo_path = context.user_data["temp_photo"]
        location_data = {
            "latitude": location.latitude,
            "longitude": location.longitude,
        }

        # Save local path and location
        context.user_data["local_photos"].append(local_photo_path)
        context.user_data["photo_locations"].append(location_data)

        logger.info(
            "location_received_for_photo",
            task_id=context.user_data["task_id"],
            photo_number=len(context.user_data["local_photos"]),
            lat=location.latitude,
            lon=location.longitude,
        )

        # Upload photo to Supabase (in background while user responds)
        try:
            photo_number = len(context.user_data["local_photos"])
            supabase_url = await self.storage_service.upload_image(
                local_photo_path,
                context.user_data["task_id"],
                photo_number
            )
            context.user_data["photos"].append(supabase_url)

            logger.info(
                "photo_uploaded_to_supabase",
                task_id=context.user_data["task_id"],
                photo_number=photo_number,
                url=supabase_url
            )
        except Exception as e:
            logger.error(
                "supabase_upload_failed",
                task_id=context.user_data["task_id"],
                error=str(e)
            )
            # Save local path as fallback
            context.user_data["photos"].append(local_photo_path)

        # Ask if user wants to send more photos
        keyboard = [["Yes", "No, continue"]]
        reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)

        await update.message.reply_text(
            f"📍 Location saved for photo {len(context.user_data['photos'])}.\n\n"
            "Do you want to send another photo from a different area?",
            reply_markup=reply_markup
        )

        return WAITING_MORE_PHOTOS

    async def check_more_photos(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ):
        """Asks if user wants to send more photos"""
        response = update.message.text

        if response == "Yes":
            await update.message.reply_text(
                "Perfect, send me the next photo.",
                reply_markup=ReplyKeyboardRemove()
            )
            return WAITING_PHOTO
        else:
            # No more photos, process task
            await update.message.reply_text(
                f"Got it. Processing {len(context.user_data['photos'])} photo(s)... ⏳",
                reply_markup=ReplyKeyboardRemove()
            )

            # Analyze images and estimate
            await self._process_task_estimation(update, context)

            return WAITING_CONFIRMATION

    async def _process_task_estimation(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ):
        """Processes task: analyzes images individually, aggregates and quotes"""
        try:
            local_photos = context.user_data["local_photos"]  # Local paths for analysis
            photo_locations = context.user_data["photo_locations"]
            description = context.user_data["description"]
            total_photos = len(local_photos)

            # 1. Analyze EACH photo individually with its location
            # Analysis uses local files because OpenAI Vision needs the file
            waste_analyses = []
            for i, (local_photo_path, location_data) in enumerate(zip(local_photos, photo_locations), 1):
                await update.message.reply_text(
                    f"🔍 Analyzing photo {i}/{total_photos}..."
                )

                # Create Location object for this photo
                photo_location = Location(**location_data)

                # Analyze using local path
                analysis = await self.image_service.analyze_single_image(
                    local_photo_path, description, photo_location
                )
                waste_analyses.append(analysis)

                logger.info(
                    "photo_analyzed",
                    task_id=context.user_data["task_id"],
                    photo=i,
                    volume=analysis.estimated_volume_m3
                )

            context.user_data["waste_analyses"] = waste_analyses

            # 2. Aggregate all analyses (for statistics)
            total_estimation = self.waste_estimation_service.aggregate_waste_analysis(
                waste_analyses
            )
            context.user_data["total_waste_estimation"] = total_estimation

            # 3. Calculate professional quote
            await update.message.reply_text("💰 Calculating professional quote...")

            detailed_quote = self.pricing_service.calculate_professional_quote(waste_analyses)
            context.user_data["detailed_quote"] = detailed_quote

            # 4. Present quote to user
            await self._present_professional_quote(update, context, detailed_quote)

        except Exception as e:
            logger.error("estimation_error", error=str(e), task_id=context.user_data["task_id"])
            await update.message.reply_text(
                "❌ There was an error processing your task. Please try again later."
            )
            return ConversationHandler.END

    async def _present_professional_quote(self, update, context, detailed_quote):
        """Presents detailed professional quote to user"""
        message = f"""
✅ **Analysis Complete**

{detailed_quote.breakdown}

Do you accept this quote?
"""

        # Confirmation keyboard
        keyboard = [["Yes", "No"]]
        reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)

        await update.message.reply_text(message, reply_markup=reply_markup)

    async def receive_confirmation(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ):
        """Receives user confirmation"""
        response = update.message.text

        if response == "Yes":
            await self._confirm_task(update, context)
        else:
            await update.message.reply_text(
                "Understood. Task has been cancelled.\n"
                "Use /new_task when you want to quote another task.",
                reply_markup=ReplyKeyboardRemove(),
            )

        return ConversationHandler.END

    async def _confirm_task(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Confirms task with external API"""
        await update.message.reply_text(
            "Confirming your task... ⏳", reply_markup=ReplyKeyboardRemove()
        )

        # Create Task object
        # Convert DetailedPriceQuote to legacy PriceQuote for API compatibility
        detailed_quote = context.user_data.get("detailed_quote")
        if detailed_quote:
            from backend.src.models.task import PriceQuote
            legacy_quote = PriceQuote(
                estimated_hours=detailed_quote.total_time_hours,
                people_count=detailed_quote.total_people,
                hourly_rate=0,  # Not applicable in new system
                total_price=detailed_quote.total_price,
                breakdown=detailed_quote.breakdown
            )
        else:
            legacy_quote = None

        # Use first location as general task location (legacy)
        first_location_data = context.user_data["photo_locations"][0]

        task = Task(
            task_id=context.user_data["task_id"],
            user_id=update.effective_user.id,
            description=context.user_data["description"],
            location=Location(**first_location_data),
            photo_urls=context.user_data["photos"],  # Supabase URLs
            waste_analyses=context.user_data.get("waste_analyses"),
            total_waste_estimation=context.user_data.get("total_waste_estimation"),
            estimation=context.user_data.get("estimation"),  # Legacy
            quote=legacy_quote,
            status="confirmed",
            confirmed_at=datetime.now(),
        )

        # Confirm with external API (send complete crowdfunding payload)
        # Use first location as general reference (specific ones are in waste_analyses)
        general_location = Location(**first_location_data)
        result = await self.api_service.confirm_task(
            task, detailed_quote, general_location
        )

        if result.success:
            logger.info(
                "task_confirmed",
                task_id=task.task_id,
                code=result.confirmation_code,
                tx_hash=result.tx_hash,
                contract_address=result.contract_address
            )

            # Build message with blockchain data
            message = (
                f"✅ {result.message}\n\n"
                f"**Confirmation Code:** `{result.confirmation_code}`\n"
            )

            if result.tx_hash:
                message += f"**Transaction Hash:** `{result.tx_hash}`\n"

            if result.contract_address:
                message += f"**Contract Address:** `{result.contract_address}`\n"

            message += "\nThank you for using EcoAgent! 🌱"

            await update.message.reply_text(message)
        else:
            logger.error("task_confirmation_failed", task_id=task.task_id, error=result.message)

            await update.message.reply_text(
                f"❌ {result.message}\n\n"
                "Please try again later or contact support."
            )

        # Clean up local temporary files after confirming
        await self._cleanup_local_files(context)

    async def _cleanup_local_files(self, context: ContextTypes.DEFAULT_TYPE):
        """Cleans up local temporary files after confirming task"""
        local_photos = context.user_data.get("local_photos", [])

        for local_path in local_photos:
            try:
                if os.path.exists(local_path):
                    os.remove(local_path)
                    logger.info("local_file_deleted", path=local_path)
            except Exception as e:
                logger.warning("local_file_deletion_failed", path=local_path, error=str(e))
