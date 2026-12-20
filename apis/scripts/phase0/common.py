"""Shared helpers for Phase 0 validation probes."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

APIS_ROOT = Path(__file__).resolve().parents[2]
FIXTURES_DIR = APIS_ROOT / "tests" / "fixtures" / "phase0"
REPORTS_DIR = APIS_ROOT / "reports" / "phase0"


def load_manifest() -> list[dict[str, str]]:
    data = json.loads((FIXTURES_DIR / "manifest.json").read_text(encoding="utf-8"))
    docs: list[dict[str, str]] = data["documents"]
    return docs


def load_fixture_text(filename: str) -> str:
    return (FIXTURES_DIR / filename).read_text(encoding="utf-8")


def write_report(name: str, payload: dict[str, Any]) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out = REPORTS_DIR / f"{name}.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out
