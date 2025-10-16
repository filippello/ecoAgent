# -*- coding: utf-8 -*-
"""
Main Telegram bot for EcoAgent
"""
import sys
import os
from pathlib import Path

# Add project root directory to path
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    filters,
    ContextTypes,
)

from config import config
from utils.logger import configure_logger, get_logger
from handlers.task_handler import TaskHandler

# Conversation states
(
    WAITING_DESCRIPTION,
    WAITING_PHOTO,
    WAITING_LOCATION_FOR_PHOTO,
    WAITING_MORE_PHOTOS,
    WAITING_CONFIRMATION,
) = range(5)

logger = get_logger(__name__)


class EcoAgentBot:
    """EcoAgent Telegram Bot"""

    def __init__(self):
        self.task_handler = TaskHandler()
        configure_logger(config.LOG_LEVEL)

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handler for /start command"""
        user = update.effective_user
        logger.info("user_started_bot", user_id=user.id, username=user.username)

        await update.message.reply_text(
            f"Hello {user.first_name}! 👋\n\n"
            "I'm **EcoAgent**, your assistant for ecological tasks.\n\n"
            "I can help you:\n"
            "✅ Estimate the cost of cleanup jobs\n"
            "✅ Calculate how many people and hours you need\n"
            "✅ Coordinate service confirmation\n\n"
            "To start, use the command /new_task"
        )

    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Cancels current conversation"""
        await update.message.reply_text(
            "Task cancelled. Use /new_task when you want to start again."
        )
        return ConversationHandler.END

    def create_application(self):
        """Creates and configures bot application"""
        # Create application with longer timeouts
        application = (
            Application.builder()
            .token(config.TELEGRAM_BOT_TOKEN)
            .read_timeout(30)  # Increase read timeout to 30 seconds
            .write_timeout(30)  # Increase write timeout to 30 seconds
            .connect_timeout(30)  # Increase connection timeout to 30 seconds
            .pool_timeout(30)  # Increase pool timeout to 30 seconds
            .build()
        )

        # Conversation handler for new tasks
        conv_handler = ConversationHandler(
            entry_points=[CommandHandler("new_task", self.task_handler.start_new_task)],
            states={
                WAITING_DESCRIPTION: [
                    MessageHandler(
                        filters.TEXT & ~filters.COMMAND,
                        self.task_handler.receive_description,
                    )
                ],
                WAITING_PHOTO: [
                    MessageHandler(filters.PHOTO, self.task_handler.receive_photo),
                ],
                WAITING_LOCATION_FOR_PHOTO: [
                    MessageHandler(filters.LOCATION, self.task_handler.receive_location)
                ],
                WAITING_MORE_PHOTOS: [
                    MessageHandler(
                        filters.Regex("^(Yes|No, continue)$"),
                        self.task_handler.check_more_photos,
                    )
                ],
                WAITING_CONFIRMATION: [
                    MessageHandler(
                        filters.Regex("^(Yes|No)$"),
                        self.task_handler.receive_confirmation,
                    )
                ],
            },
            fallbacks=[CommandHandler("cancel", self.cancel)],
            conversation_timeout=600,  # 10 minutes timeout for entire conversation
        )

        # Add handlers
        application.add_handler(CommandHandler("start", self.start))
        application.add_handler(conv_handler)

        return application

    def run(self):
        """Runs the bot"""
        logger.info("starting_bot")
        config.validate()

        application = self.create_application()
        application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    bot = EcoAgentBot()
    bot.run()
