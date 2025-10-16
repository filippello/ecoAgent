# -*- coding: utf-8 -*-
"""
Servicio para subir imágenes a Supabase Storage
"""
import os
import asyncio
from datetime import datetime
from typing import Optional
from pathlib import Path

from supabase import create_client, Client
from config import config
from utils.logger import get_logger

logger = get_logger(__name__)


class StorageService:
    """Service to manage image uploads to Supabase Storage"""

    def __init__(self):
        """Initializes Supabase client"""
        if not config.SUPABASE_URL or not config.SUPABASE_SERVICE_ROLE_KEY:
            raise ValueError("Missing Supabase credentials in configuration")

        self.supabase: Client = create_client(
            config.SUPABASE_URL,
            config.SUPABASE_SERVICE_ROLE_KEY  # Use Service Role for backend operations
        )
        self.bucket_name = config.SUPABASE_BUCKET_NAME
        logger.info("storage_service_initialized", bucket=self.bucket_name)

    async def upload_image(
        self,
        local_path: str,
        task_id: str,
        photo_number: int
    ) -> str:
        """
        Sube una imagen a Supabase Storage con reintentos

        Args:
            local_path: Path local del archivo a subir
            task_id: ID de la tarea (para organizar en carpetas)
            photo_number: Número de foto (para nombre único)

        Returns:
            URL pública de la imagen en Supabase

        Raises:
            Exception: Si falla después de todos los reintentos
        """
        max_retries = 3
        retry_delay = 1  # segundos

        for attempt in range(max_retries):
            try:
                # Generate unique file name
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                file_extension = Path(local_path).suffix
                remote_path = f"{task_id}/{timestamp}_photo_{photo_number}{file_extension}"

                logger.info(
                    "uploading_image_to_supabase",
                    local_path=local_path,
                    remote_path=remote_path,
                    attempt=attempt + 1
                )

                # Leer archivo
                with open(local_path, "rb") as f:
                    file_data = f.read()

                # Upload to Supabase Storage (synchronous operation, run in thread pool)
                await asyncio.to_thread(
                    self._upload_sync,
                    remote_path,
                    file_data
                )

                # Build public URL
                public_url = self._get_public_url(remote_path)

                logger.info(
                    "image_uploaded_successfully",
                    remote_path=remote_path,
                    public_url=public_url
                )

                return public_url

            except Exception as e:
                logger.error(
                    "upload_image_failed",
                    local_path=local_path,
                    attempt=attempt + 1,
                    error=str(e)
                )

                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 2  # Backoff exponencial
                else:
                    # Last attempt failed
                    raise Exception(f"Error al subir imagen después de {max_retries} intentos: {str(e)}")

    def _upload_sync(self, remote_path: str, file_data: bytes):
        """Synchronous method to upload file to Supabase"""
        self.supabase.storage.from_(self.bucket_name).upload(
            path=remote_path,
            file=file_data,
            file_options={"content-type": "image/jpeg"}
        )

    def _get_public_url(self, remote_path: str) -> str:
        """
        Obtiene la URL pública del archivo subido

        Args:
            remote_path: Path del archivo en Supabase Storage

        Returns:
            URL pública del archivo
        """
        # Public URL of Supabase Storage
        public_url = self.supabase.storage.from_(self.bucket_name).get_public_url(remote_path)
        return public_url

    async def delete_image(self, remote_path: str) -> bool:
        """
        Elimina una imagen de Supabase Storage

        Args:
            remote_path: Path del archivo en Supabase Storage

        Returns:
            True si se eliminó exitosamente
        """
        try:
            await asyncio.to_thread(
                self.supabase.storage.from_(self.bucket_name).remove,
                [remote_path]
            )
            logger.info("image_deleted", remote_path=remote_path)
            return True
        except Exception as e:
            logger.error("delete_image_failed", remote_path=remote_path, error=str(e))
            return False
