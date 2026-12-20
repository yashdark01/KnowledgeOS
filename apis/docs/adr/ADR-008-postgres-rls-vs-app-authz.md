# ADR-008: Supabase PostgreSQL vs AWS RDS vs DynamoDB

- **Status:** Accepted
- **Decision:** No local PostgreSQL container. Use managed **Supabase PostgreSQL** (`SUPABASE_URL`, `SUPABASE_API_KEY`, `DATABASE_URL`) during dev/MVP behind `MetadataRepository`, with single-flag swaps to **AWS RDS PostgreSQL** (`USE_AWS_RDS=true`) or **AWS DynamoDB** (`USE_AWS_DYNAMODB=true`).
