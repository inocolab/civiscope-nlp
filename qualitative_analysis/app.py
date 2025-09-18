import os

import boto3
from mistralai import Mistral


try:
    import transformers
except ImportError:
    print("---------- Please install transformers package")

from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord
from aws_lambda_powertools.utilities.typing import LambdaContext

from libs.enum.qualitative_analysis_type import QualitativeAnalysisType
from libs.services.qualitative_analysis_service import QualitativeAnalysisService
from libs.schemas.analysis_response import AnalysisType
from libs.utils import (
    EventParser,
    paginate_s3_objects,
    send_analysis,
)

processor = BatchProcessor(event_type=EventType.SQS)
logger = Logger(service="qualitative-analysis")

s3_client = boto3.client("s3")

INITIAL_BACKOFF = 2
DEFAULT_PROMPT = """
Voici un ensemble de commentaires et résumés de commentaires relatifs à une concertation 
pour un article de loi, délimité par des triple backticks:
```{docs}```
Tu es un agent du ministère de la transition écologique, 
chargé de produire un rapport pour cette concertation.
Rédige un paragraphe de résumé en français listant les arguments {sentiment_prompt} à l'article de loi.
Ne prendre pas en compte les commentaires qui ne sont pas {sentiment_prompt} à l'article de loi.
La réponse doit être seulement un paragraphe en français.
"""

#
# class AnalysisError(Exception):
#     pass

#
# def run_analysis(
#     data, qualitative_analysis_type, file_content=None, max_retries=7, **kwargs
# ):
#     """Lance l'analyse qualitative."""
#     if file_content is None:
#         file_content = "null"
#
#     bedrock_retries = 0
#
#     prompt = kwargs.get("prompt", DEFAULT_PROMPT)
#     bedrock_analysis = BedrockAnalysis(prompt=prompt)
#
#     while bedrock_retries < max_retries:
#         try:
#             logger.debug(f"length of data is {len(data)}")
#             logger.debug("last resume", extra={"text": file_content})
#             result = bedrock_analysis(
#                 docs=data, sentiment_prompt=qualitative_analysis_type
#             )
#             return result
#
#         except ClientError as e:
#             if e.response["Error"]["Code"] != "ServiceUnavailableException":
#                 logger.error("Erreur Bedrock", exc_info=e)
#                 break
#
#             wait_time = (2**bedrock_retries) * INITIAL_BACKOFF
#             time.sleep(wait_time)
#             bedrock_retries += 1
#             continue
#
#         except Exception as e:
#             logger.exception(e)
#             send_anomaly_event(
#                 source="ia-nlp.qualitative-analysis",
#                 error=e.response if hasattr(e, "response") else {"error": str(e)},
#                 state=StateProcess.finish,
#                 message="Qualitative Analysis Failed",
#                 **kwargs,
#             )
#             return None
#
#     logger.info(f"Failure with Bedrock after {bedrock_retries} attempts.")
#
#     mistral_retries = 0
#     logger.info("Switching to Mistral AI...")
#     mistral_analysis = MistralAnalysis(prompt=prompt)
#
#     while mistral_retries < max_retries:
#         try:
#             result = mistral_analysis.analyse(
#                 docs=data, sentiment_prompt=qualitative_analysis_type
#             )
#             logger.info(f"Result mistral: {result}")
#             return result
#
#         except SDKError as e:
#             if "Requests rate limit exceeded" not in str(e):
#                 logger.exception("Erreur Mistral", exc_info=e)
#                 send_anomaly_event(
#                     source="ia-nlp.qualitative-analysis",
#                     error=e.response if hasattr(e, "response") else {"error": str(e)},
#                     state=StateProcess.finish,
#                     message="Qualitative Analysis Failed",
#                     **kwargs,
#                 )
#                 break
#
#             wait_time = 2**mistral_retries * INITIAL_BACKOFF
#             time.sleep(wait_time)
#             mistral_retries += 1
#             continue
#
#         except Exception as e:
#             logger.exception("Error occurred using API Mistral AI")
#             send_anomaly_event(
#                 source="ia-nlp.qualitative-analysis",
#                 error=e.response if hasattr(e, "response") else {"error": str(e)},
#                 state=StateProcess.finish,
#                 message="Qualitative Analysis Failed",
#                 **kwargs,
#             )
#             return None
#
#     logger.info(
#         f"Failure with Mistral after {mistral_retries} retries and Bedrock after {bedrock_retries} attempts"
#     )
#     raise AnalysisError(
#         f"Failure with Mistral after {mistral_retries} retries and Bedrock after {bedrock_retries} attempts"
#     )


def record_handler(record: SQSRecord):
    event = record.json_body

    bucket_name: str = event["detail"]["bucketName"]
    object_key: str = event["detail"]["objectKey"]
    analysis_id = event["detail"]["analysisId"]
    analysis_type = event["detail"]["qualitativeAnalysisType"]
    qualitative_analysis_number = event["detail"]["qualitativeAnalysisNumber"]
    total_lot = int(event["detail"]["total_lot"])

    event_parse = EventParser(bucket_name, object_key)

    base_key = f"{event_parse.object_folder_str}/{analysis_id}/{analysis_type}"

    summary_keys = paginate_s3_objects(
        bucket_name, f"{base_key}/summary", max_keys=total_lot
    )

    contents = []
    logger.info(f"Total keys found {len(summary_keys)} for analysis ID: {analysis_id}")
    for key in summary_keys:
        file_content = (
            s3_client.get_object(Bucket=bucket_name, Key=key)["Body"]
            .read()
            .decode("utf-8")
        )
        contents.append(file_content)

    mistral_client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])
    qualitative_analysis_service = QualitativeAnalysisService(
        data_list=contents,
        sentiment=QualitativeAnalysisType(analysis_type),
        summary_type="final",
        mistral_client=mistral_client,
        model="mistral-large-latest",
    )

    final_result = qualitative_analysis_service.analyse()

    send_analysis(
        bucket_name,
        object_key,
        detail_type="*.analysis.storer",
        source="ia-nlp.qualitative-analysis",
        result={
            "qualitativeAnalysisNumber": qualitative_analysis_number,
            "qualitativeAnalysisType": analysis_type,
            "text": final_result,
            "analysisId": analysis_id,
        },
        analysis_type=AnalysisType.QUALITATIVE,
    )


@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )
