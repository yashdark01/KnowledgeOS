# ADR-001: LightRAG Runtime Topology

- **Status:** Proposed (pending live container spike verification)
- **Decision:** Run **LightRAG** as a dedicated Docker container (`ghcr.io/hkuds/lightrag`) on `knowledgeos-net`, accessed solely through `LightRAGHTTPStore` behind the `RAGStore` port. Retain `StubLightRAGStore` for zero-cost offline CI tests.
- **Next step:** Pin exact image tag after verifying `/health`, `X-LightRAG-Workspace`, and multi-process safety against Postgres + Neo4j.
