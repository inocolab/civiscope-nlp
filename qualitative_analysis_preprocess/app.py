import os
import uuid
import asyncio

from aws_lambda_powertools import Logger

from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)

from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord
from aws_lambda_powertools.utilities.typing import LambdaContext
from mistralai import Mistral

from libs.analysis.sentiment_classifier import SentimentClassifier
from libs.enum.qualitative_analysis_type import QualitativeAnalysisType
from libs.data_preprocessor import DataPreprocessor
from libs.utils import EventParser, send_analysis
from libs.services.comment_clustering_service import CommentClusteringService

processor = BatchProcessor(event_type=EventType.SQS)

logger = Logger(service="qualitative-analysis-preprocess")


def record_handler(record: SQSRecord):

    event = record.json_body

    bucket_name: str = event["detail"]["bucketName"]
    object_key: str = event["detail"]["objectKey"]
    qualitative_analysis_number: int = int(event["detail"]["qualitativeAnalysisNumber"])
    event_parse = EventParser(bucket_name, object_key)
    destination_key = event_parse.download_file_parser()

    data_processor = DataPreprocessor(destination_key)
    data_processor.read_file()
    data_list = data_processor.extract_title_and_text()
    mistral_client = Mistral(api_key=os.getenv("MISTRAL_API_KEY"))
    sentiment_classifier = SentimentClassifier(mistral_client)
    clustering_service = CommentClusteringService(mistral_client)
    comments_classified = asyncio.run(sentiment_classifier.classify(data_list))

    favorable_cluster = clustering_service.cluster_and_select(
        comments_classified.get("positive")
    )
    defavorable_cluster = clustering_service.cluster_and_select(
        comments_classified.get("negative")
    )
    logger.info(f"favorable_cluster {len(favorable_cluster)}")
    logger.info(f"defavorable_cluster {len(defavorable_cluster)}")
    for _ in range(qualitative_analysis_number):
        qualitative_analysis_id = str(uuid.uuid4())
        for idx, cluster in enumerate(favorable_cluster):
            send_analysis(
                bucket_name,
                object_key,
                detail_type="*.analysis.chunk",
                source="ia-nlp.qualitative-analysis-preprocess",
                analysisId=qualitative_analysis_id,
                qualitative_analysis_number=qualitative_analysis_number,
                qualitativeAnalysisType=QualitativeAnalysisType.positive.value,
                comments=cluster,
                lot_id=idx,
                total_lot=len(favorable_cluster),
            )

        for idx, cluster in enumerate(defavorable_cluster):
            send_analysis(
                bucket_name,
                object_key,
                detail_type="*.analysis.chunk",
                source="ia-nlp.qualitative-analysis-preprocess",
                analysisId=qualitative_analysis_id,
                qualitative_analysis_number=qualitative_analysis_number,
                qualitativeAnalysisType=QualitativeAnalysisType.negative.value,
                comments=cluster,
                lot_id=idx,
                total_lot=len(defavorable_cluster),
            )
        qualitative_analysis_number -= 1

    # send_analysis(
    #     bucket_name,
    #     object_key,
    #     detail_type="*.analysis.chunk",
    #     source="ia-nlp.qualitative-analysis-preprocess",
    #     analysisId=identifier,
    #     qualitative_analysis_number=qualitative_analysis_number,
    #     qualitativeAnalysisType="favorables",
    # )
    # send_analysis(
    #     bucket_name,
    #     object_key,
    #     detail_type="*.analysis.chunk",
    #     source="ia-nlp.qualitative-analysis-preprocess",
    #     analysisId=identifier,
    #     qualitative_analysis_number=qualitative_analysis_number,
    #     qualitativeAnalysisType="défavorables",
    # )
    # qualitative_analysis_number -= 1


@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )
