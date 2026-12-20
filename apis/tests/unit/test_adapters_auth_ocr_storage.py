"""Unit tests for Auth, OCR, and Storage adapters."""

from __future__ import annotations

import io
from unittest.mock import MagicMock, patch

import pytest
from docx import Document as DocxDocument
from pypdf import PdfWriter

from knowledgeos.adapters.auth.local_jwt import LocalJWTAuthProvider
from knowledgeos.adapters.ocr.azure_docint import AzureDocIntelligenceOCR
from knowledgeos.adapters.ocr.local_oss import LocalOSSOCR
from knowledgeos.adapters.storage.azure_blob import AzureBlobStorage
from knowledgeos.adapters.storage.in_memory import InMemoryObjectStorage
from knowledgeos.adapters.storage.s3_compat import S3CompatibleStorage
from knowledgeos.domain.errors import (
    AuthenticationError,
    NotFoundError,
    ProviderNotConfiguredError,
)


def test_local_jwt_password_and_token_lifecycle() -> None:
    with pytest.raises(ProviderNotConfiguredError):
        LocalJWTAuthProvider(secret_key="short")

    auth = LocalJWTAuthProvider(secret_key="a" * 32, expire_minutes=30)
    h1 = auth.hash_password("StrongPass123!")
    h2 = auth.hash_password("StrongPass123!")
    assert h1 != h2
    assert auth.verify_password("StrongPass123!", h1) is True
    assert auth.verify_password("WrongPass!", h1) is False
    assert auth.verify_password("x", "not-a-valid-bcrypt-hash") is False

    tok = auth.create_access_token(user_id="usr_1", email="a@acme.com")
    claims = auth.decode_access_token(tok)
    assert claims == {"user_id": "usr_1", "email": "a@acme.com"}

    other = LocalJWTAuthProvider(secret_key="b" * 32)
    with pytest.raises(AuthenticationError):
        other.decode_access_token(tok)

    expired = LocalJWTAuthProvider(secret_key="a" * 32, expire_minutes=-1)
    bad_tok = expired.create_access_token(user_id="usr_1", email="a@acme.com")
    with pytest.raises(AuthenticationError):
        auth.decode_access_token(bad_tok)


async def test_local_oss_ocr_plain_pdf_and_docx() -> None:
    ocr = LocalOSSOCR()
    txt = await ocr.extract(b"Hello KnowledgeOS", mime_type="text/plain", filename="note.txt")
    assert "Hello KnowledgeOS" in txt.text

    # Synthetic valid empty PDF
    pdf_buf = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(pdf_buf)
    pdf_res = await ocr.extract(
        pdf_buf.getvalue(), mime_type="application/pdf", filename="blank.pdf"
    )
    assert isinstance(pdf_res.text, str)

    # Synthetic valid DOCX
    docx_buf = io.BytesIO()
    doc = DocxDocument()
    doc.add_paragraph("Enterprise Architecture Guide")
    doc.save(docx_buf)
    docx_res = await ocr.extract(
        docx_buf.getvalue(),
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename="guide.docx",
    )
    assert "Enterprise Architecture Guide" in docx_res.text


async def test_in_memory_storage_crud_and_presign() -> None:
    store = InMemoryObjectStorage()
    key = "ten_a/ws_b/doc_1/hello.txt"
    await store.put(key, b"payload", content_type="text/plain")
    assert await store.get(key) == b"payload"
    url = await store.presign_put(key, content_type="text/plain", expires_in=600)
    assert url.startswith("https://")
    assert key in url
    await store.delete(key)
    with pytest.raises(NotFoundError):
        await store.get(key)


async def test_s3_compat_storage_mocked_boto3() -> None:
    fake_client = MagicMock()
    body_mock = MagicMock()
    body_mock.read.return_value = b"s3-bytes"
    fake_client.get_object.return_value = {"Body": body_mock}
    fake_client.generate_presigned_url.return_value = "https://s3.local/presigned"

    with patch("boto3.client", return_value=fake_client):
        store = S3CompatibleStorage(
            bucket="kos-bucket",
            endpoint_url="http://127.0.0.1:9000",
            region="us-east-1",
            access_key="key",
            secret_key="secret",
        )
        await store.put("k/1", b"abc", content_type="text/plain")
        fake_client.put_object.assert_called_once()
        assert await store.get("k/1") == b"s3-bytes"
        url = await store.presign_put("k/1", content_type="text/plain", expires_in=300)
        assert url == "https://s3.local/presigned"
        await store.delete("k/1")
        fake_client.delete_object.assert_called_once()


def test_azure_adapters_missing_config_guard() -> None:
    with pytest.raises(ProviderNotConfiguredError):
        AzureDocIntelligenceOCR(endpoint="", api_key="")
    with pytest.raises(ProviderNotConfiguredError):
        AzureBlobStorage(account_url="", container="kos")
