"""PDF processing service - extract text and images from PDF documents."""
import io
from pathlib import Path
from typing import List, Tuple, Optional
from uuid import UUID
from dataclasses import dataclass

import fitz  # PyMuPDF
from PIL import Image

from app.services.storage_service import storage_service


@dataclass
class PageData:
    """Data extracted from a single PDF page."""
    page_number: int
    text: str
    image_path: Optional[str] = None
    width: int = 0
    height: int = 0


class PDFService:
    """Service for processing PDF documents."""

    def __init__(self, dpi: int = 150):
        """
        Initialize PDF service.

        Args:
            dpi: Resolution for rendering page images (default 150)
        """
        self.dpi = dpi
        self.zoom = dpi / 72  # PDF default is 72 DPI

    async def process_pdf(
        self,
        job_id: UUID,
        pdf_path: str
    ) -> List[PageData]:
        """
        Process a PDF file and extract text and images from each page.

        Args:
            job_id: Job ID for storage
            pdf_path: Path to the PDF file

        Returns:
            List of PageData objects for each page
        """
        pages: List[PageData] = []

        doc = fitz.open(pdf_path)

        try:
            for page_num in range(len(doc)):
                page = doc[page_num]

                # Extract text
                text = page.get_text("text")

                # Render page as image
                mat = fitz.Matrix(self.zoom, self.zoom)
                pix = page.get_pixmap(matrix=mat)

                # Convert to PIL Image and save
                img_data = pix.tobytes("png")
                image_filename = f"page_{page_num + 1}.png"
                image_path = await storage_service.save_bytes(
                    job_id,
                    image_filename,
                    img_data
                )

                pages.append(PageData(
                    page_number=page_num + 1,
                    text=text.strip(),
                    image_path=image_path,
                    width=pix.width,
                    height=pix.height
                ))

        finally:
            doc.close()

        return pages

    async def process_image(
        self,
        job_id: UUID,
        image_path: str
    ) -> List[PageData]:
        """
        Process an image file (PNG/JPG) as a single-page document.

        Args:
            job_id: Job ID for storage
            image_path: Path to the image file

        Returns:
            List with single PageData object
        """
        # For images, we don't have text to extract
        # The AI model will need to OCR it from the image
        img = Image.open(image_path)

        # Copy to storage
        image_filename = f"page_1{Path(image_path).suffix}"
        with open(image_path, "rb") as f:
            saved_path = await storage_service.save_upload(
                job_id,
                image_filename,
                f
            )

        return [PageData(
            page_number=1,
            text="",  # No text - model will OCR
            image_path=saved_path,
            width=img.width,
            height=img.height
        )]

    def get_page_count(self, pdf_path: str) -> int:
        """Get the number of pages in a PDF."""
        doc = fitz.open(pdf_path)
        try:
            return len(doc)
        finally:
            doc.close()

    async def extract_text_only(self, pdf_path: str) -> str:
        """Extract all text from a PDF without rendering images."""
        doc = fitz.open(pdf_path)
        text_parts = []

        try:
            for page in doc:
                text_parts.append(page.get_text("text"))
        finally:
            doc.close()

        return "\n\n".join(text_parts)


pdf_service = PDFService()
