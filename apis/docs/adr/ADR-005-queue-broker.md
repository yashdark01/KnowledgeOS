# ADR-005: Queue & Event Bus Strategy

- **Status:** Accepted
- **Decision:** Use **Redis Streams** (`MessageQueue`) and **Redis Pub/Sub** (`EventBus`) locally—no separate broker container needed right now. All producers/consumers exchange broker-agnostic JSON envelopes (`domain/events.py`) carrying `idempotency_key` and `trace_id`, allowing drop-in swaps to **AWS SQS**, **SNS**, or **EventBridge** later.
