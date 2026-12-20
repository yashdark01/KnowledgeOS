"""Unit tests for external storage connectors (S3Prefix & HTTPSUrl)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from knowledgeos.adapters.connectors.https_url import HTTPSUrlConnector, _validate_url
from knowledgeos.adapters.connectors.s3_prefix import S3PrefixConnector
from knowledgeos.domain.errors import KnowledgeOSError
from knowledgeos.services.connector_service import redact_config


def test_redact_config_masks_secrets() -> None:
    out = redact_config({"bucket": "kos", "secret_key": "abc", "api_key": "xyz", "prefix": "docs/"})
    assert out == {"bucket": "kos", "secret_key": "***", "api_key": "***", "prefix": "docs/"}


def test_https_url_ssrf_guards() -> None:
    _validate_url("https://example.com/policy.txt")
    for bad in (
        "http://example.com/a.txt",
        "https://localhost/secret",
        "https://127.0.0.1/admin",
        "https://10.0.0.5/internal",
        "https://169.254.169.254/latest/meta-data",
    ):
        with pytest.raises(KnowledgeOSError):
            _validate_url(bad)


async def test_s3_prefix_connector_mocked_boto3() -> None:
    fake = MagicMock()
    fake.list_objects_v2.return_value = {
        "Contents": [
            {"Key": "docs/"},
            {"Key": "docs/ignore.exe"},
            {"Key": "docs/guide.txt"},
        ]
    }
    body = MagicMock()
    body.read.return_value = b"Hello from S3"
    fake.get_object.return_value = {"Body": body}

    with patch("boto3.client", return_value=fake):
        conn = S3PrefixConnector()
        items = await conn.list_and_fetch({"bucket": "my-bucket", "prefix": "docs/"})
    assert len(items) == 1
    assert items[0].filename == "guide.txt"
    assert items[0].content == b"Hello from S3"

    with pytest.raises(KnowledgeOSError):
        await HTTPSUrlConnector().list_and_fetch({"urls": []})
    with pytest.raises(KnowledgeOSError):
        await S3PrefixConnector().list_and_fetch({})
