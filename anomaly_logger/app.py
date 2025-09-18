from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord
from aws_lambda_powertools.utilities.typing import LambdaContext

from libs.schemas.analysis_response import AnalysisType
from libs.utils import send_analysis

processor = BatchProcessor(event_type=EventType.SQS)
logger = Logger(service="anomaly-logger")


def record_handler(record: SQSRecord):
    event = record.json_body
    logger.debug("Event received", extra={"event": event})

    bucket_name: str = event["detail"]["bucketName"]
    object_key: str = event["detail"]["objectKey"]
    qualitative_analysis_number: int = int(event["detail"]["qualitativeAnalysisNumber"])
    qualitative_analysis_type = event["detail"]["qualitativeAnalysisType"]
    data = event["detail"]["chunk"]
    chunk_id = event["detail"]["chunkId"]
    total_chunks = event["detail"]["totalChunks"]
    analysis_id = event["detail"]["analysisId"]
    lot_id = event["detail"]["lotId"]

    send_analysis(
        bucket_name,
        object_key,
        detail_type="*.analysis.storer",
        source="ia-nlp.anomaly",
        result={
            "qualitativeAnalysisNumber": qualitative_analysis_number,
            "qualitativeAnalysisType": qualitative_analysis_type,
            "analysisId": analysis_id,
            "totalChunks": total_chunks,
            "chunkId": chunk_id,
            "lotId": lot_id,
            "text": data,
        },
        analysis_type=AnalysisType.ANOMALY,
    )


@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )
