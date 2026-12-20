"""AWS EventBridge EventBus adapter (future production swap; IAM role auth)."""

from __future__ import annotations

from knowledgeos.domain.errors import ProviderNotConfiguredError
from knowledgeos.domain.events import DomainEvent


class AWSEventBridgeBus:
    def __init__(self, *, bus_name: str, region: str = "us-east-1") -> None:
        if not bus_name:
            raise ProviderNotConfiguredError(
                "AWS_EVENTBRIDGE_BUS_NAME is required for aws_eventbridge EventBus."
            )
        self._bus_name = bus_name
        self._region = region

    async def publish_event(self, event: DomainEvent) -> None:
        raise NotImplementedError("Wire boto3 events.put_events when EventBridge is enabled.")

    async def aclose(self) -> None:
        return None
