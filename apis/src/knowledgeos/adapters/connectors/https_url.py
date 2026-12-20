"""HTTPS URL allow-list external storage connector adapter (SSRF-safe)."""

from __future__ import annotations

import ipaddress
import mimetypes
from typing import Any
from urllib.parse import urlparse

import httpx

from knowledgeos.domain.errors import KnowledgeOSError
from knowledgeos.ports.connector import ConnectorItem


def _validate_url(url: str, *, allow_private: bool = False) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"https"} and not (allow_private and parsed.scheme == "http"):
        raise KnowledgeOSError(f"Connector URL must use https:// (got '{parsed.scheme}').")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise KnowledgeOSError("Connector URL is missing a hostname.")
    if not allow_private:
        if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
            raise KnowledgeOSError(f"Private/loopback URL host '{host}' is blocked.")
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise KnowledgeOSError(f"Private IP URL host '{host}' is blocked.")
        except ValueError:
            pass


class HTTPSUrlConnector:
    connector_type = "https_url"

    def __init__(self, *, timeout: float = 15.0, allow_private: bool = False) -> None:
        self._timeout = timeout
        self._allow_private = allow_private

    async def list_and_fetch(self, config: dict[str, Any]) -> list[ConnectorItem]:
        urls_raw = config.get("urls")
        if not isinstance(urls_raw, list) or not urls_raw:
            raise KnowledgeOSError("HTTPS connector requires a non-empty 'urls' list in config.")
        urls = [str(u).strip() for u in urls_raw if str(u).strip()][:20]
        for u in urls:
            _validate_url(u, allow_private=self._allow_private)

        items: list[ConnectorItem] = []
        async with httpx.AsyncClient(timeout=self._timeout, follow_redirects=False) as client:
            for u in urls:
                resp = await client.get(u)
                resp.raise_for_status()
                path = urlparse(u).path
                filename = path.rsplit("/", 1)[-1] or "remote_document.txt"
                content_type = resp.headers.get("Content-Type", "").split(";", 1)[0].strip()
                mime = content_type or mimetypes.guess_type(filename)[0] or "text/plain"
                items.append(
                    ConnectorItem(key=u, filename=filename, mime_type=mime, content=resp.content)
                )
        return items
