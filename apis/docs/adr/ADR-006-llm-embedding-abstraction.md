# ADR-006: LLM & Embedding Abstraction + LiteLLM Gateway

- **Status:** Accepted
- **Decision:** Isolate all LLM and embedding calls behind `LLMProvider` and `EmbeddingProvider` ports via DI (`container.py`). Run **LiteLLM** as a dedicated proxy middleware container (`--profile gateway`) for auto-fallback, retries, RPM/TPM rate limiting, tenant-scoped Redis caching, cost tracking, and observability across OpenAI, Azure OpenAI, Ollama, and Bedrock.
- **Validation Evidence:** `apis/tests/phase0/test_di_container.py`, `infra/litellm/config.yaml`.
