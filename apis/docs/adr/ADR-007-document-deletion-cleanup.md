# ADR-007: Document Deletion & Index Cleanup

- **Status:** Proposed (pending live container spike verification)
- **Decision:** Follow PRD §8.4 state flow (`deleting` → exclude from retrieval → delete derived records → verify zero retrievable chunks). Test both unique-entity and shared-entity deletion via `04_deletion_probe.py`.
