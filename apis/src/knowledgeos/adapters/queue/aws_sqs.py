"""AWS SQS queue adapter (future production swap; uses EC2/ECS IAM role)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.events import MessageEnvelope


class AWSSQSQueue:
    def __init__(self, *, queue_url: str, dlq_url: str = "", region: str = "us-east-1") -> None:
        if not queue_url:
            raise ProviderNotConfiguredError("AWS_SQS_QUEUE_URL is required for aws_sqs queue.")
        self._queue_url = queue_url
        self._dlq_url = dlq_url
        self._region = region

    async def publish(self, message: MessageEnvelope) -> str:
        raise NotImplementedError("Wire boto3 SQS send_message when SQS is enabled.")

    async def receive(self, *, max_messages: int = 1) -> list[MessageEnvelope]:
        raise NotImplementedError("Wire boto3 SQS receive_message when SQS is enabled.")

    async def ack(self, job_id: str) -> None:
        raise NotImplementedError("Wire boto3 SQS delete_message when SQS is enabled.")

    async def nack_to_dlq(self, message: MessageEnvelope, *, reason: str) -> None:
        raise NotImplementedError("Wire boto3 SQS DLQ send_message when SQS is enabled.")

    async def aclose(self) -> None:
        return None
