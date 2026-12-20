"""S3/MinIO prefix external storage connector adapter."""

from __future__ import annotations

import asyncio
import mimetypes
from typing import Any

import boto3  # type: ignore[import-untyped]

from knowledgeos.domain.errors import KnowledgeOSError
from knowledgeos.ports.connector import ConnectorItem

_ALLOWED_EXTS = (".txt", ".md", ".pdf", ".docx")


class S3PrefixConnector:
    connector_type = "s3_prefix"

    async def list_and_fetch(self, config: dict[str, Any]) -> list[ConnectorItem]:
        bucket = str(config.get("bucket") or "").strip()
        prefix = str(config.get("prefix") or "").strip()
        region = str(config.get("region") or "us-east-1").strip()
        endpoint_url = str(config.get("endpoint_url") or "").strip() or None
        max_files = max(1, min(int(config.get("max_files") or 20), 50))
        if not bucket:
            raise KnowledgeOSError("S3 connector requires 'bucket' in config.")

        def _sync_fetch() -> list[ConnectorItem]:
            kwargs: dict[str, Any] = {"region_name": region}
            if endpoint_url:
                kwargs["endpoint_url"] = endpoint_url
            client = boto3.client("s3", **kwargs)
            resp = client.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=max_files * 2)
            items: list[ConnectorItem] = []
            for obj in resp.get("Contents", []) or []:
                key = str(obj.get("Key") or "")
                if not key or key.endswith("/"):
                    continue
                if not key.lower().endswith(_ALLOWED_EXTS):
                    continue
                filename = key.rsplit("/", 1)[-1]
                mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
                raw = client.get_object(Bucket=bucket, Key=key)["Body"].read()
                items.append(ConnectorItem(key=key, filename=filename, mime_type=mime, content=raw))
                if len(items) >= max_files:
                    break
            return items

        return await asyncio.to_thread(_sync_fetch)
