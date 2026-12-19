"""Check live connectivity to PostgreSQL (Supabase / AWS RDS) and Qdrant Cloud.

Reads credentials strictly from `apis/.env` via `Settings`. Never logs
passwords, connection strings, or API keys.
"""

from __future__ import annotations

import asyncio
from urllib.parse import urlparse

import asyncpg
import httpx

from knowledgeos.config import Settings


def _safe_host(url: str) -> str:
    parsed = urlparse(url)
    return parsed.hostname or "<unset>"


async def check_postgres(settings: Settings) -> bool:
    url = settings.effective_database_url
    label = "AWS RDS PostgreSQL" if settings.use_aws_rds else "Supabase PostgreSQL"
    if not url:
        print(f"[SKIP] {label}: DATABASE_URL is empty.")
        return False

    host = _safe_host(url)
    print(f"[INFO] Connecting to {label} host={host} ...")
    try:
        conn = await asyncpg.connect(dsn=url, timeout=15)
        try:
            version = await conn.fetchval("SELECT version()")
            exts = await conn.fetch(
                "SELECT extname, extversion FROM pg_extension "
                "WHERE extname IN ('vector', 'pgcrypto') ORDER BY extname"
            )
            ext_summary = ", ".join(f"{r['extname']}={r['extversion']}" for r in exts) or "none"
            print(f"[PASS] {label}: connected ({str(version).split(',')[0]})")
            print(f"       extensions: {ext_summary}")
            return True
        finally:
            await conn.close()
    except Exception as exc:
        print(f"[FAIL] {label}: {type(exc).__name__}: {exc}")
        return False


async def check_qdrant(settings: Settings) -> bool:
    url = settings.qdrant_url.rstrip("/")
    api_key = settings.qdrant_api_key
    if not url:
        print("[SKIP] Qdrant Cloud: QDRANT_URL is empty.")
        return False

    host = _safe_host(url)
    print(f"[INFO] Connecting to Qdrant Cloud host={host} ...")
    headers = {"api-key": api_key} if api_key else {}
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{url}/collections", headers=headers)
            resp.raise_for_status()
            payload = resp.json()
            collections = [c["name"] for c in payload.get("result", {}).get("collections", [])]
            print(
                f"[PASS] Qdrant Cloud: HTTP {resp.status_code}, "
                f"collections={len(collections)} {collections}"
            )
            return True
    except Exception as exc:
        print(f"[FAIL] Qdrant Cloud: {type(exc).__name__}: {exc}")
        return False


async def main() -> int:
    settings = Settings()
    pg_ok = await check_postgres(settings)
    qd_ok = await check_qdrant(settings)
    return 0 if (pg_ok and qd_ok) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
