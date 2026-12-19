from pathlib import Path
from typing import List, Tuple

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class PDFProcessor:
    """Loads PDF files and splits them into metadata-enriched text chunks."""

    def __init__(self) -> None:
        settings = get_settings()
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def process_pdf(
        self,
        file_path: Path,
        document_id: str,
        user_id: str,
        filename: str,
    ) -> Tuple[List[Document], int]:
        """Extract text from a PDF, split into chunks, and attach metadata.

        Returns:
            Tuple of (chunk_documents, total_page_count).
        """
        logger.info("Loading PDF '%s' (doc_id=%s)", filename, document_id)
        loader = PyPDFLoader(str(file_path))
        pages = loader.load()
        page_count = len(pages)

        if page_count == 0:
            raise ValueError("The PDF contains no readable pages.")

        # Normalize page numbers to 1-based indexing before splitting
        non_empty_pages: List[Document] = []
        for idx, page in enumerate(pages):
            text = (page.page_content or "").strip()
            if not text:
                continue
            raw_page = page.metadata.get("page", idx)
            page_number = int(raw_page) + 1 if isinstance(raw_page, int) else idx + 1
            page.metadata = {
                "document_id": document_id,
                "user_id": user_id,
                "filename": filename,
                "page": page_number,
            }
            non_empty_pages.append(page)

        if not non_empty_pages:
            raise ValueError(
                "No extractable text was found in this PDF (it may be scanned or image-only)."
            )

        chunks = self.splitter.split_documents(non_empty_pages)
        for chunk_idx, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = chunk_idx

        logger.info(
            "Processed '%s': %d pages -> %d chunks",
            filename,
            page_count,
            len(chunks),
        )
        return chunks, page_count
