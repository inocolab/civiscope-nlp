import boto3
from aws_lambda_powertools import Logger

from libs.boto import EventBridgeClient

logger = Logger(level="INFO")


class EventsService:
    def __init__(self, events_client: EventBridgeClient = None) -> None:
        if events_client is None:
            events_client: EventBridgeClient = boto3.client("events")
        self._events_client = events_client

    def send_events(self, events: list):
        return self._events_client.put_events(Entries=events)

    def send_event(self, event: dict[str, str]):
        logger.info(f"Sending event: {event}")
        return self._events_client.put_events(Entries=[event])
