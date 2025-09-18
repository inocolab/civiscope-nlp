from typing import TYPE_CHECKING

from aws_lambda_powertools import Logger

logger = Logger(level="INFO")

if TYPE_CHECKING:
    logger.info("Import clients typing from boto3")
    from mypy_boto3_events import EventBridgeClient
else:
    logger.info("Ignore clients typing")
    EventBridgeClient = object
