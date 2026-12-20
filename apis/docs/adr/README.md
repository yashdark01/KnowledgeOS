# Architecture Decision Records (ADRs)

Backend architectural decisions for KnowledgeOS (aligned with `docs/KnowledgeOS_PRD.md` §20).

| ADR | Title | Status |
|---|---|---|
| [ADR-001](ADR-001-lightrag-runtime-topology.md) | LightRAG runtime topology (container vs embedded) | Proposed |
| [ADR-002](ADR-002-storage-isolation-mechanism.md) | Isolation mechanism across vector, graph, and KV | Proposed |
| [ADR-003](ADR-003-vector-database.md) | Vector database selection (Qdrant Cloud + pgvector) | Accepted |
| [ADR-004](ADR-004-graph-database.md) | Graph database selection | Proposed |
| [ADR-005](ADR-005-queue-broker.md) | Redis Streams/PubSub vs AWS SQS/SNS/EventBridge | Accepted |
| [ADR-006](ADR-006-llm-embedding-abstraction.md) | LLM & embedding abstraction + LiteLLM gateway | Accepted |
| [ADR-007](ADR-007-document-deletion-cleanup.md) | Document deletion and index cleanup | Proposed |
| [ADR-008](ADR-008-postgres-rls-vs-app-authz.md) | Supabase PostgreSQL vs AWS RDS vs DynamoDB | Accepted |
| [ADR-009](ADR-009-deployment-platform.md) | AWS ECR + EC2 (with future ECS/EKS path) & GitHub Actions | Accepted |
| [ADR-010](ADR-010-query-concurrency-backpressure.md) | Query concurrency and backpressure | Proposed |
