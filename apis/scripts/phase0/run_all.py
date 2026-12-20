"""Run all Phase 0 validation probes via the DI Container and save a JSON report."""

from __future__ import annotations

import argparse
import asyncio
import importlib
import sys
from pathlib import Path
from typing import Any

# Ensure local scripts/phase0 modules resolve cleanly when invoked directly
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from common import write_report  # noqa: E402

from knowledgeos.config import Settings  # noqa: E402
from knowledgeos.container import build_container  # noqa: E402

PROBE_MODULES = [
    "01_capabilities_probe",
    "02_isolation_probe",
    "03_multiprocess_probe",
    "04_deletion_probe",
]


async def main() -> int:
    parser = argparse.ArgumentParser(description="Run KnowledgeOS Phase 0 probes.")
    parser.add_argument("--llm", default="stub", help="LLM provider override")
    parser.add_argument("--embeddings", default="stub", help="Embedding provider override")
    parser.add_argument("--rag-mode", default="stub", help="RAG mode: stub | http")
    args = parser.parse_args()

    settings = Settings(
        llm_provider=args.llm,
        embedding_provider=args.embeddings,
        rag_mode=args.rag_mode,
    )
    container = build_container(settings)
    results: list[dict[str, Any]] = []
    try:
        for mod_name in PROBE_MODULES:
            mod = importlib.import_module(mod_name)
            # Use a clean RAG instance per probe when running in stub mode
            scoped = container.for_instance()
            res = await mod.run_probe(scoped)
            results.append(res)
            await scoped.aclose()
    finally:
        await container.aclose()

    all_passed = all(r["passed"] for r in results)
    summary = {"passed": all_passed, "rag_mode": args.rag_mode, "results": results}
    report_path = write_report("validation_run", summary)
    print(f"Phase 0 probes {'PASSED' if all_passed else 'FAILED'} -> {report_path}")
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"  [{status}] {r['probe']}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
