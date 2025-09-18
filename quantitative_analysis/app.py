from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord
from aws_lambda_powertools.utilities.typing import LambdaContext
from libs.analysis.quantitative_analyser import QuantitativeAnalyser
from libs.schemas.analysis_response import AnalysisType
from libs.schemas.get_results_response import StateProcess
from libs.utils import send_analysis, send_anomaly_event

processor = BatchProcessor(event_type=EventType.SQS)
logger = Logger()


def record_handler(record: SQSRecord):

    body = record.json_body

    bucket_name: str = body["detail"]["bucketName"]
    object_key: str = body["detail"]["objectKey"]
    current_lot = int(body["detail"]["currentLot"])
    total_lot = int(body["detail"]["totalLot"])

    logger.info(f"Processing {object_key} in batch: lot {current_lot}/{total_lot}")
    quantitative_analysis_number: int = int(
        body["detail"]["quantitativeAnalysisNumber"]
    )
    comments = body["detail"]["comments"]

    try:
        quantitative_analyser: QuantitativeAnalyser = QuantitativeAnalyser()
        # quantitative_analysis_response: QuantitativeAnalysisResponse = (
        #     quantitative_analyser(data, bucketName=bucket_name, objectKey=object_key)
        # )
        # sentiment = quantitative_analyser.infer_text(
        #     comments, bucketName=bucket_name, objectKey=object_key
        # )
        sentiments_result = quantitative_analyser.infer_text_batch(comments)

    except Exception as e:
        logger.exception(e)
        send_anomaly_event(
            source="ia-nlp.quantitative-analysis",
            bucketName=bucket_name,
            objectKey=object_key,
            error=e.response if hasattr(e, "response") else {"error": str(e)},
            state=StateProcess.finish,
            message="Quantitative Analysis Failed",
        )
        return False

    logger.info(
        "Finish",
        extra={
            **body["detail"],
            "quantitativeAnalysisNumber": quantitative_analysis_number,
            "comments": comments,
            "sentiments": sentiments_result,
            "current_lot": current_lot,
            "total_lot": total_lot,
        },
    )
    send_analysis(
        bucket_name,
        object_key,
        detail_type="*.analysis.storer",
        source="ia-nlp.quantitative-analysis",
        result={
            **body["detail"],
            "quantitativeAnalysisNumber": quantitative_analysis_number,
            "comments": comments,
            "sentiments": sentiments_result,
        },
        analysis_type=AnalysisType.QUANTITATIVE,
    )


@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )
