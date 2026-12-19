# ADR-010: Query Concurrency & Backpressure

- **Status:** Proposed
- **Decision:** Enforce explicit request timeouts (`REQUEST_TIMEOUT_SECONDS`), LiteLLM gateway rate limits (RPM/TPM), and graceful shutdown (`container.aclose()`). Stage concurrency benchmarks (25/50/100/200/400 clients) in Phase 5.
