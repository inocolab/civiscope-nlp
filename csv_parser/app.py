import os
import re
from datetime import timedelta

import boto3
from aws_lambda_powertools import Logger, Metrics
from aws_lambda_powertools.metrics import MetricUnit
from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord
from aws_lambda_powertools.utilities.typing import LambdaContext
from botocore.exceptions import ClientError
from libs.data_preprocessor import DataPreprocessor
from libs.schemas.get_results_response import StateProcess
from libs.utils import EventParser, send_analysis, send_anomaly_event

processor = BatchProcessor(event_type=EventType.SQS)
logger = Logger()
metrics = Metrics()
s3_client = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["RESULT_IA_TABLE"])

PATTERN = (
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\b-(.*)"
)


# @tracer.capture_method
def record_handler(record: SQSRecord):
    metrics.add_metric(name="FileUploaded", unit=MetricUnit.Count, value=1)

    event = record.json_body

    bucket_name: str = event["detail"]["bucket"]["name"]
    object_key: str = event["detail"]["object"]["key"]

    # Retrieve the apiKey from the S3 object metadata
    try:
        response = s3_client.head_object(Bucket=bucket_name, Key=object_key)
        api_key = response.get("Metadata", {}).get("apikey")
    except ClientError as e:
        logger.exception(e)
        send_anomaly_event(
            source="ia-nlp.csv-parser",
            bucketName=bucket_name,
            objectKey=object_key,
            error=e.response if hasattr(e, "response") else {"error": str(e)},
            state=StateProcess.finish,
            message="Failed to retrieve apiKey from S3 object metadata",
        )
        return False

    if not api_key:
        logger.error("apiKey not found in S3 object metadata")
        send_anomaly_event(
            source="ia-nlp.csv-parser",
            bucketName=bucket_name,
            objectKey=object_key,
            error={"error": "apiKey not found in S3 object metadata"},
            state=StateProcess.finish,
            message="apiKey not found in S3 object metadata",
        )
        return False

    event_parse = EventParser(bucket_name, object_key)
    destination_key = event_parse.download_file_parser()

    data_processor = DataPreprocessor(destination_key)
    match = re.search(PATTERN, event_parse.object_key_file)

    if match:
        origin_file_name = match.group(1)
    else:
        origin_file_name = event_parse.object_key_file

    logger.debug(f"File name is : {origin_file_name}")

    try:
        csv_reader = data_processor.preprocess()
        # data_processor.extract_title_and_text()
        data_processor.write_processed_data(csv_reader)

    except Exception as e:
        logger.exception(e)
        send_anomaly_event(
            source="ia-nlp.csv-parser",
            bucketName=bucket_name,
            objectKey=object_key,
            error=e.response if hasattr(e, "response") else {"error": str(e)},
            state=StateProcess.finish,
            message="CSV parsing failed",
        )
        return False

    target_key = f"target/{event_parse.object_key_date}/{event_parse.object_key_file}"
    try:
        table.put_item(
            Item={
                "expirationDate": int(
                    (event_parse.object_key_date_parse + timedelta(days=30)).timestamp()
                ),
                "fileName": f"{event_parse.object_key_file}",
                "originFileName": origin_file_name,
                "date": int(event_parse.object_key_date_parse.timestamp() * 10000),
                "state": "PROCESS",
                "hashedApiKey": api_key,
            }
        )
        s3_client.upload_file(
            destination_key,
            bucket_name,
            target_key,
        )
        send_analysis(
            bucket_name,
            target_key,
            detail_type="*.analysis.run",
            source="ia-nlp.csv-parser",
            qualitative_analysis_number=2,
            quantitative_analysis_number=1,
        )

    except ClientError as e:
        logger.exception(e)
        send_anomaly_event(
            bucketName=bucket_name,
            objectKey=object_key,
            error=e.response,
            state=StateProcess.finish,
        )
        return False

    return True


@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )
