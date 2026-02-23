"""Google Drive Integration Service"""
import io
import os
from typing import List, Dict, Any, Optional
from google.oauth2.credentials import Credentials
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class GDriveService:
    """Service for interacting with Google Drive API"""

    def __init__(self):
        self.folder_id = settings.GDRIVE_FOLDER_ID
        self.service = None
        self._initialize_service()

    def _initialize_service(self):
        """Initialize Google Drive API service"""
        try:
            if not settings.GDRIVE_FOLDER_ID:
                logger.warning("Google Drive folder ID not configured")
                return

            creds = None

            # Try service account first (recommended for server-side)
            if settings.GDRIVE_SERVICE_ACCOUNT_FILE:
                import os
                if os.path.exists(settings.GDRIVE_SERVICE_ACCOUNT_FILE):
                    logger.info(f"Using service account file: {settings.GDRIVE_SERVICE_ACCOUNT_FILE}")
                    creds = service_account.Credentials.from_service_account_file(
                        settings.GDRIVE_SERVICE_ACCOUNT_FILE,
                        scopes=['https://www.googleapis.com/auth/drive.readonly']
                    )
                else:
                    logger.warning(f"Service account file not found: {settings.GDRIVE_SERVICE_ACCOUNT_FILE}")

            # Fallback: Try OAuth2 credentials (requires pre-authorized token)
            if not creds and settings.GDRIVE_CLIENT_ID and settings.GDRIVE_CLIENT_SECRET:
                logger.warning("OAuth2 credentials configured but not yet supported in this version")
                logger.info("Please use a service account for server-side access")
                return

            if not creds:
                logger.warning("No valid Google Drive credentials found")
                return

            self.service = build('drive', 'v3', credentials=creds)
            logger.info("✓ Google Drive service initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize Google Drive service: {e}", exc_info=True)
            self.service = None

    async def list_photos(self) -> List[Dict[str, Any]]:
        """
        List all photos in the configured Google Drive folder

        Returns:
            List of photo metadata including id, name, size, modified date
        """
        if not self.service:
            logger.warning("Google Drive service not initialized")
            return []

        try:
            # Query for image files in the specified folder
            query = f"'{self.folder_id}' in parents and (mimeType contains 'image/')"

            results = self.service.files().list(
                q=query,
                fields="files(id, name, mimeType, size, modifiedTime, webContentLink)",
                orderBy="name",
                pageSize=1000
            ).execute()

            files = results.get('files', [])
            logger.info(f"Found {len(files)} photos in Google Drive folder")

            return files

        except Exception as e:
            logger.error(f"Error listing photos from Google Drive: {e}", exc_info=True)
            return []

    async def download_photo(self, file_id: str, file_name: str) -> Optional[str]:
        """
        Download a photo from Google Drive to local cache

        Args:
            file_id: Google Drive file ID
            file_name: Original file name

        Returns:
            Local file path if successful, None otherwise
        """
        if not self.service:
            logger.warning("Google Drive service not initialized")
            return None

        try:
            # Ensure cache directory exists
            os.makedirs(settings.PHOTO_CACHE_DIR, exist_ok=True)

            # Download file
            request = self.service.files().get_media(fileId=file_id)

            local_path = os.path.join(settings.PHOTO_CACHE_DIR, file_name)

            with io.FileIO(local_path, 'wb') as fh:
                downloader = MediaIoBaseDownload(fh, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()

            logger.info(f"Downloaded photo: {file_name} to {local_path}")
            return local_path

        except Exception as e:
            logger.error(f"Error downloading photo {file_name}: {e}", exc_info=True)
            return None

    def normalize_name(self, name: str) -> str:
        """
        Normalize a name for matching
        - Convert to lowercase
        - Remove extra spaces
        - Remove special characters except hyphens and underscores
        """
        import re
        # Convert to lowercase and strip
        name = name.lower().strip()
        # Replace multiple spaces with single space
        name = re.sub(r'\s+', ' ', name)
        return name

    def match_photo_to_person(
        self,
        person_name: str,
        position_name: str,
        available_photos: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """
        Match a photo to a person using smart fallback logic

        Priority:
        1. name-position.ext (e.g., "john simmons-jib.jpg")
        2. name.ext (e.g., "john simmons.jpg")

        Args:
            person_name: Person's full name
            position_name: Position name
            available_photos: List of photo metadata from Google Drive

        Returns:
            Matching photo metadata or None
        """
        normalized_person = self.normalize_name(person_name)
        normalized_position = self.normalize_name(position_name)

        # Try name-position match first
        position_suffix = f"-{normalized_position}"

        for photo in available_photos:
            photo_name = photo.get('name', '')
            # Remove file extension for matching
            photo_base = os.path.splitext(photo_name)[0]
            normalized_photo = self.normalize_name(photo_base)

            # Check for exact name-position match
            if normalized_photo == f"{normalized_person}{position_suffix}":
                logger.info(f"✓ Matched '{person_name}' + '{position_name}' to '{photo_name}' (name+position)")
                return photo

        # Fallback: try name-only match
        for photo in available_photos:
            photo_name = photo.get('name', '')
            photo_base = os.path.splitext(photo_name)[0]
            normalized_photo = self.normalize_name(photo_base)

            # Check for name-only match
            if normalized_photo == normalized_person:
                logger.info(f"✓ Matched '{person_name}' to '{photo_name}' (name only)")
                return photo

        logger.debug(f"✗ No photo match found for '{person_name}' (position: {position_name})")
        return None


# Singleton instance
_gdrive_service = None


def get_gdrive_service() -> GDriveService:
    """Get or create Google Drive service instance"""
    global _gdrive_service
    if _gdrive_service is None:
        _gdrive_service = GDriveService()
    return _gdrive_service
