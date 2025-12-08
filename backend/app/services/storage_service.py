"""File storage service for handling uploaded documents."""
import os
import shutil
from pathlib import Path
from typing import BinaryIO, Optional
from uuid import UUID

from app.core.config import settings


class StorageService:
    """Service for storing and retrieving uploaded files."""

    def __init__(self, base_path: Optional[str] = None):
        self.base_path = Path(base_path or "uploads")
        self.base_path.mkdir(parents=True, exist_ok=True)

    def get_job_directory(self, job_id: UUID) -> Path:
        """Get the storage directory for a job."""
        job_dir = self.base_path / str(job_id)
        job_dir.mkdir(parents=True, exist_ok=True)
        return job_dir

    async def save_upload(
        self,
        job_id: UUID,
        filename: str,
        file_content: BinaryIO
    ) -> str:
        """
        Save an uploaded file to storage.

        Args:
            job_id: The job ID
            filename: Original filename
            file_content: File content (binary)

        Returns:
            The storage path where the file was saved
        """
        job_dir = self.get_job_directory(job_id)
        file_path = job_dir / filename

        with open(file_path, "wb") as f:
            shutil.copyfileobj(file_content, f)

        return str(file_path)

    async def save_bytes(
        self,
        job_id: UUID,
        filename: str,
        content: bytes
    ) -> str:
        """Save bytes directly to storage."""
        job_dir = self.get_job_directory(job_id)
        file_path = job_dir / filename

        with open(file_path, "wb") as f:
            f.write(content)

        return str(file_path)

    def get_file_path(self, job_id: UUID, filename: str) -> Path:
        """Get the full path to a file."""
        return self.base_path / str(job_id) / filename

    def file_exists(self, job_id: UUID, filename: str) -> bool:
        """Check if a file exists."""
        return self.get_file_path(job_id, filename).exists()

    def read_file(self, job_id: UUID, filename: str) -> bytes:
        """Read a file's contents."""
        file_path = self.get_file_path(job_id, filename)
        with open(file_path, "rb") as f:
            return f.read()

    def delete_job_files(self, job_id: UUID) -> None:
        """Delete all files for a job."""
        job_dir = self.base_path / str(job_id)
        if job_dir.exists():
            shutil.rmtree(job_dir)

    def list_files(self, job_id: UUID) -> list[str]:
        """List all files in a job's directory."""
        job_dir = self.base_path / str(job_id)
        if not job_dir.exists():
            return []
        return [f.name for f in job_dir.iterdir() if f.is_file()]


storage_service = StorageService()
