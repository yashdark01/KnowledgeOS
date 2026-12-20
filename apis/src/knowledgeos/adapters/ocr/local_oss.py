"""Local open-source OCR/text extraction adapter (TXT, MD, CSV, PDF, DOCX)."""

from __future__ import annotations

import asyncio
import io

from docx import Document as DocxDocument
from pypdf import PdfReader

from knowledgeos.domain.errors import KnowledgeOSError
from knowledgeos.domain.models import ExtractedDocument


class LocalOSSOCR:
    @staticmethod
    def _extract_pdf(data: bytes) -> tuple[str, int]:
        reader = PdfReader(io.BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages).strip(), len(reader.pages)

    @staticmethod
    def _extract_docx(data: bytes) -> tuple[str, int]:
        doc = DocxDocument(io.BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs).strip(), max(1, len(paragraphs) // 40 + 1)

    async def extract(
        self, data: bytes, *, mime_type: str, filename: str = ""
    ) -> ExtractedDocument:
        lower_name = filename.lower()
        if mime_type.startswith("text/") or lower_name.endswith((".txt", ".md", ".csv")):
            return ExtractedDocument(
                text=data.decode("utf-8", errors="replace"),
                page_count=1,
                metadata={"filename": filename, "mime_type": mime_type},
                provider="local_oss",
            )
        if mime_type == "application/pdf" or lower_name.endswith(".pdf"):
            text, pages = await asyncio.to_thread(self._extract_pdf, data)
            return ExtractedDocument(
                text=text,
                page_count=pages,
                metadata={"filename": filename, "mime_type": "application/pdf"},
                provider="local_oss:pypdf",
            )
        if (
            mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            or lower_name.endswith(".docx")
        ):
            text, pages = await asyncio.to_thread(self._extract_docx, data)
            return ExtractedDocument(
                text=text,
                page_count=pages,
                metadata={"filename": filename, "mime_type": mime_type},
                provider="local_oss:python-docx",
            )
        raise KnowledgeOSError(
            f"Unsupported file type '{mime_type}' ({filename}). Supported: PDF, DOCX, TXT, MD, CSV."
        )

    async def aclose(self) -> None:
        return None
