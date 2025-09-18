import os

import boto3
from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord
from aws_lambda_powertools.utilities.typing import LambdaContext
from botocore.exceptions import ClientError
from mistralai import Mistral

from libs.enum.qualitative_analysis_type import QualitativeAnalysisType
from libs.utils import (
    EventParser,
    paginate_s3_objects,
    send_analysis,
)
from libs.services.qualitative_analysis_service import QualitativeAnalysisService

processor = BatchProcessor(event_type=EventType.SQS)
logger = Logger(service="qualitative-analysis-chunk")
s3_client = boto3.client("s3")

MAX_TOKENS = 4000
PROMPT = """
Voici un ensemble de résumés de commentaires relatifs à une concertation 
pour un article de loi, délimité par des triple backticks:
```{docs}```
Tu es un agent du ministère de la transition écologique, 
chargé de produire un rapport pour cette concertation.
Rédige un paragraphe de résumé en français listant les arguments {sentiment_prompt} à l'article de loi.
Ne prendre pas en compte les arguments qui ne sont pas {sentiment_prompt} à l'article de loi.
La réponse doit être seulement un paragraphe en français.
"""


def record_handler(record: SQSRecord):
    event = record.json_body
    bucket_name: str = event["detail"]["bucketName"]
    object_key: str = event["detail"]["objectKey"]
    analysis_id = event["detail"]["analysisId"]
    analysis_type = event["detail"]["qualitativeAnalysisType"]
    qualitative_analysis_number = event["detail"]["qualitativeAnalysisNumber"]
    comments = event["detail"]["comments"]
    lot_id = event["detail"]["lot_id"]
    total_lot = int(event["detail"]["total_lot"])

    event_parse = EventParser(bucket_name, object_key)

    base_key = f"{event_parse.object_folder_str}/{analysis_id}/{analysis_type}"
    summary_key = f"{base_key}/summary_{lot_id}.txt"
    mistral_client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])
    qualitative_analysis_service = QualitativeAnalysisService(
        data_list=comments,
        sentiment=QualitativeAnalysisType(analysis_type),
        summary_type="cluster",
        mistral_client=mistral_client,
    )
    result = qualitative_analysis_service.analyse()
    logger.info(f"Summary key: {summary_key} and result: {result}")
    s3_client.put_object(Bucket=bucket_name, Key=summary_key, Body=result)

    keys = paginate_s3_objects(bucket_name, base_key, max_keys=total_lot)

    if total_lot > len(keys):
        return
    elif total_lot == len(keys):
        lock_key = f"{base_key}/_final.lock"

        try:
            s3_client.head_object(Bucket=bucket_name, Key=lock_key)
            logger.info(
                f"Final summary already processed for analysis ID {analysis_id}"
            )
            return
        except ClientError as e:
            if e.response["Error"]["Code"] != "404":
                raise

        s3_client.put_object(Bucket=bucket_name, Key=lock_key, Body=b"lock")
        logger.info(f"ID {analysis_id}, send event for final summary")
        send_analysis(
            bucket_name,
            object_key,
            detail_type="*.analysis.run",
            source="ia-nlp.qualitative-analysis-chunk",
            analysisId=analysis_id,
            qualitative_analysis_number=qualitative_analysis_number,
            qualitativeAnalysisType=analysis_type,
            total_lot=total_lot,
        )


# def handler_analysis_preprocess(event):
#     bucket_name: str = event["bucketName"]
#     object_key: str = event["objectKey"]
#     qualitative_analysis_number: int = int(event["qualitativeAnalysisNumber"])
#     identifier = event["analysisId"]
#     qualitative_analysis_type = event["qualitativeAnalysisType"]
#
#     event_parse = EventParser(bucket_name, object_key)
#     destination_key = event_parse.download_file_parser()
#
#     data_processor = DataPreprocessor(destination_key)
#     data_processor.read_file()
#     datas = data_processor.extract_title_and_text(join="\n")
#     chunks = wrap_chunk_text(datas, MAX_TOKENS)
#     total_chunks = len(chunks)
#
#     for i, chunk in enumerate(chunks):
#         send_analysis(
#             bucket_name,
#             object_key,
#             detail_type="*.analysis.run",
#             source="ia-nlp.qualitative-analysis-chunk",
#             analysisId=identifier,
#             qualitative_analysis_number=qualitative_analysis_number,
#             qualitativeAnalysisType=qualitative_analysis_type,
#             chunk=chunk,
#             chunkId=i + 1,
#             lotId=1,
#             totalChunks=total_chunks,
#         )
#
#
# def handler_analysis(event: dict):
#     bucket_name: str = event["bucketName"]
#     object_key: str = event["objectKey"]
#     total_chunks = event["totalChunks"]
#     analysis_id = event["analysisId"]
#     lot_id = int(event["lotId"])
#     qualitative_analysis_type = event["qualitativeAnalysisType"]
#
#     event_parse = EventParser(bucket_name, object_key)
#
#     base_key = f"{event_parse.object_folder_str}/{analysis_id}/{qualitative_analysis_type}/{lot_id}/"
#
#     keys = paginate_s3_objects(bucket_name, base_key, max_keys=total_chunks)
#     if keys is None:
#         return
#
#     chunks = list(get_chunks(keys))
#     total_chunks = len(chunks)
#
#     for i, chunk in enumerate(chunks):
#         contents = []
#         for key in chunk:
#             file_content = (
#                 s3_client.get_object(Bucket=bucket_name, Key=key)["Body"]
#                 .read()
#                 .decode("utf-8")
#             )
#             contents.append(file_content)
#
#         send_analysis(
#             bucket_name,
#             object_key,
#             detail_type="*.analysis.run",
#             source="ia-nlp.qualitative-analysis-chunk",
#             **{
#                 **event,
#                 "lotId": lot_id + 1,
#                 "chunkId": i + 1,
#                 "chunk": wrap_chunk_text("\n".join(contents), MAX_TOKENS),
#                 "totalChunks": total_chunks,
#                 "prompt": PROMPT,
#             },
#         )


@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )
