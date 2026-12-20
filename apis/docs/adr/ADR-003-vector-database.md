# ADR-003: Vector Database Selection

- **Status:** Accepted
- **Options:** PostgreSQL (`pgvector`, matches AWS RDS PostgreSQL) vs **Qdrant Cloud cluster** (`QDRANT_URL` + `QDRANT_API_KEY`).
- **Decision:** No local Qdrant Docker container. Support managed **Qdrant Cloud cluster** via `QDRANT_URL` + `QDRANT_API_KEY` (and `pgvector` on Postgres/RDS as the built-in relational vector option).
