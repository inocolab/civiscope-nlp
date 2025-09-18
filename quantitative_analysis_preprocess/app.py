import json
import math

from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord
from aws_lambda_powertools.utilities.typing import LambdaContext
from libs.data_preprocessor import DataPreprocessor
from libs.utils import EventParser, send_analysis
from libs.services.events_service import EventsService

processor = BatchProcessor(event_type=EventType.SQS)
logger = Logger()

BATCH_SIZE = 50


def record_handler(record: SQSRecord):

    body = record.json_body

    bucket_name: str = body["detail"]["bucketName"]
    object_key: str = body["detail"]["objectKey"]
    quantitative_analysis_number: int = int(
        body["detail"]["quantitativeAnalysisNumber"]
    )

    if quantitative_analysis_number == 0:
        return True

    send_analysis(
        bucket_name,
        object_key,
        detail_type="*.analysis.run",
        source="ia-nlp.quantitative-analysis-preprocess",
        quantitative_analysis_number=quantitative_analysis_number - 1,
    )
    event_parse = EventParser(bucket_name, object_key)
    destination_key = event_parse.download_file_parser()

    data_processor = DataPreprocessor(destination_key)

    data_processor.read_file()
    datas = data_processor.extract_title_and_text()

    events_service = EventsService()

    total_comments = len(datas)
    total_lots = math.ceil(total_comments / BATCH_SIZE)
    logger.info("Total comments: %s, total lots: %s", total_comments, total_lots)

    for idx, start in enumerate(range(0, total_comments, BATCH_SIZE)):
        batch = datas[start : start + BATCH_SIZE]

        event_detail = {
            **body["detail"],
            "comments": batch,
            "totalComments": total_comments,
            "totalLot": total_lots,
            "currentLot": idx,
            "commentsInLot": len(batch),
        }
        events_service.send_event(
            {
                "Source": "ia-nlp.quantitative-analysis-preprocess",
                "DetailType": "*.analysis.run",
                "Detail": json.dumps(event_detail),
            }
        )


@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )
