"""Local open-source OCR/text extraction adapter (UTF-8 fast path; PyMuPDF/Tesseract in P2)."""

from __future__ import annotations

from knowledgeos.domain.models import ExtractedDocument


class LocalOSSOCR:
    async def extract(
        self, data: bytes, *, mime_type: str, filename: str = ""
    ) -> ExtractedDocument:
        if mime_type.startswith("text/") or filename.endswith((".txt", ".md")):
            return ExtractedDocument(
                text=data.decode("utf-8", errors="replace"),
                page_count=1,
                metadata={"filename": filename, "mime_type": mime_type},
                provider="local_oss",
            )
        raise NotImplementedError(
            f"Binary OCR for '{mime_type}' will wire PyMuPDF/Tesseract/Docling in Phase 2."
        )

    async def aclose(self) -> None:
        return None
