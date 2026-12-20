"""Check live connectivity for free-tier LLM provider API keys in `apis/.env`.

Calls lightweight model-list endpoints (zero token cost) and never prints API keys.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
from dotenv import dotenv_values

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

PROVIDERS: list[tuple[str, str, str, dict[str, str]]] = [
    ("Groq", "GROQ_API_KEY", "https://api.groq.com/openai/v1/models", {}),
    ("Gemini", "GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/models", {}),
    ("OpenRouter", "OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/models", {}),
    ("Mistral", "MISTRAL_API_KEY", "https://api.mistral.ai/v1/models", {}),
]


async def check_provider(
    client: httpx.AsyncClient,
    name: str,
    env_var: str,
    url: str,
    api_key: str,
    extra_headers: dict[str, str],
) -> bool:
    if not api_key:
        print(f"[SKIP] {name}: {env_var} is empty.")
        return False

    headers = dict(extra_headers)
    params: dict[str, str] = {}
    if name == "Gemini":
        params["key"] = api_key
    else:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        resp = await client.get(url, headers=headers, params=params)
        if resp.status_code == 200:
            body = resp.json()
            items = body.get("data") or body.get("models") or []
            print(f"[PASS] {name}: HTTP 200 (accessible models={len(items)})")
            return True
        print(f"[FAIL] {name}: HTTP {resp.status_code} ({resp.text[:140].strip()})")
        return False
    except Exception as exc:
        print(f"[FAIL] {name}: {type(exc).__name__}: {exc}")
        return False


async def main() -> int:
    values = dotenv_values(ENV_PATH)
    async with httpx.AsyncClient(timeout=15.0) as client:
        results = await asyncio.gather(
            *(
                check_provider(client, name, var, url, str(values.get(var) or ""), headers)
                for name, var, url, headers in PROVIDERS
            )
        )
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
