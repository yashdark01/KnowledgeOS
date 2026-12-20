"""S3-compatible storage adapter for both MinIO (local) and AWS S3 (EC2/ECS IAM role)."""

from __future__ import annotations

import asyncio
from typing import Any

import boto3  # type: ignore[import-untyped]
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from knowledgeos.domain.errors import NotFoundError, ProviderNotConfiguredError


class S3CompatibleStorage:
    def __init__(
        self,
        *,
        bucket: str,
        region: str = "us-east-1",
        endpoint_url: str = "",
        access_key: str = "",
        secret_key: str = "",
    ) -> None:
        if not bucket:
            raise ProviderNotConfiguredError("OBJECT_STORAGE_BUCKET is required.")
        self._bucket = bucket
        kwargs: dict[str, Any] = {"region_name": region}
        if endpoint_url:
            kwargs["endpoint_url"] = endpoint_url
        # Only pass static keys for local MinIO; on AWS EC2/ECS rely on IAM roles
        if endpoint_url and access_key and secret_key:
            kwargs["aws_access_key_id"] = access_key
            kwargs["aws_secret_access_key"] = secret_key
        self._client: Any = boto3.client("s3", **kwargs)
        self._bucket_ensured = False

    def _ensure_bucket_sync(self) -> None:
        if self._bucket_ensured:
            return
        try:
            self._client.head_bucket(Bucket=self._bucket)
        except ClientError:
            self._client.create_bucket(Bucket=self._bucket)
        self._bucket_ensured = True

    async def put(
        self, key: str, data: bytes, *, content_type: str = "application/octet-stream"
    ) -> None:
        def _op() -> None:
            self._ensure_bucket_sync()
            self._client.put_object(
                Bucket=self._bucket, Key=key, Body=data, ContentType=content_type
            )

        await asyncio.to_thread(_op)

    async def get(self, key: str) -> bytes:
        def _op() -> bytes:
            try:
                resp = self._client.get_object(Bucket=self._bucket, Key=key)
                body: bytes = resp["Body"].read()
                return body
            except ClientError as exc:
                raise NotFoundError(f"Object '{key}' not found.") from exc

        return await asyncio.to_thread(_op)

    async def delete(self, key: str) -> None:
        def _op() -> None:
            self._client.delete_object(Bucket=self._bucket, Key=key)

        await asyncio.to_thread(_op)

    async def presign_put(
        self, key: str, *, content_type: str = "application/octet-stream", expires_in: int = 900
    ) -> str:
        def _op() -> str:
            self._ensure_bucket_sync()
            url: str = self._client.generate_presigned_url(
                ClientMethod="put_object",
                Params={
                    "Bucket": self._bucket,
                    "Key": key,
                    "ContentType": content_type,
                },
                ExpiresIn=expires_in,
            )
            return url

        return await asyncio.to_thread(_op)

    async def aclose(self) -> None:
        return None
