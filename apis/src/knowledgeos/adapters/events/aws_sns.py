"""AWS SNS EventBus adapter (future production swap; IAM role auth)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.events import DomainEvent


class AWSSNSEventBus:
    def __init__(self, *, topic_arn: str, region: str = "us-east-1") -> None:
        if not topic_arn:
            raise ProviderNotConfiguredError("AWS_SNS_TOPIC_ARN is required for aws_sns EventBus.")
        self._topic_arn = topic_arn
        self._region = region

    async def publish_event(self, event: DomainEvent) -> None:
        raise NotImplementedError("Wire boto3 SNS publish when SNS is enabled.")

    async def aclose(self) -> None:
        return None
