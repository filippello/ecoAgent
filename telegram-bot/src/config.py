# -*- coding: utf-8 -*-
"""
Centralized bot configuration
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuraci�n del ecoagente"""

    # Telegram
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    # Pricing
    # for demo
    HOURLY_RATE = float(os.getenv("HOURLY_RATE", "1.0"))
    PRICE_PER_CUBIC_METER = float(os.getenv("PRICE_PER_CUBIC_METER", "2.0"))

    # original
    #HOURLY_RATE = float(os.getenv("HOURLY_RATE", "50.0"))
    #PRICE_PER_CUBIC_METER = float(os.getenv("PRICE_PER_CUBIC_METER", "10.0"))



    # External API
    EXTERNAL_API_URL = os.getenv("EXTERNAL_API_URL", "http://localhost:3000/api/crowdfunding")
    EXTERNAL_API_KEY = os.getenv("EXTERNAL_API_KEY", "mock_api_key")

    # Crowdfunding / Blockchain
    RECEIVER_WALLET_ADDRESS = os.getenv("RECEIVER_WALLET_ADDRESS", "0xAc4BDC8AA4E0F8229020cc89DE16e04CA47EbFb0")

    # Supabase Storage
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
    SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    SUPABASE_BUCKET_NAME = os.getenv("SUPABASE_BUCKET_NAME", "task-photos")

    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LLM_DEBUG_MODE = os.getenv("LLM_DEBUG_MODE", "True").lower() in ("true", "1", "yes")

    @classmethod
    def validate(cls):
        """Valida que las configuraciones requeridas est�n presentes"""
        required = ["TELEGRAM_BOT_TOKEN", "OPENAI_API_KEY", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"]
        missing = [key for key in required if not getattr(cls, key)]

        if missing:
            raise ValueError(f"Configuraci�n faltante: {', '.join(missing)}")


config = Config()
