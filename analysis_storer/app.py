import json
import os
import time
from typing import Tuple

import boto3
from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.batch import (
    BatchProcessor,
    EventType,
    process_partial_response,
)
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord
from aws_lambda_powertools.utilities.typing import LambdaContext
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from libs.schemas import GetResults
from libs.schemas.get_results_response import Parts, Results, StateProcess
from libs.utils import EventParser

processor = BatchProcessor(event_type=EventType.SQS)
logger = Logger(service="analysis-storer")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["RESULT_IA_TABLE"])
TITLE_SYNTH = "Synthèse des observations: repère et statistiques"
MAX_RETRIES = 3
# MESSAGE = """
# Cette conclusion a donné lieu à l'expression de {comments_process} contributions dont {total_comments} contribution(s) déposée(s)
# postérieurement à l'échéance fixée (le {due_date}) et {comments_reject} contributions qui ne peuvent être
# retenues au titre d'une contribution favorable ou défavorable.</br>
#
# Au final, le projet d'arrêté a recueilli <b>{comments_process} contributions recevables.</b>
#
# <b>Sur les {comments_process} avis retenus, {positive} contributions (soit {positive_percent}%) font part d'un avis
# favorable au projet d'arrêté et {negative} contributions (soit {negative_percent}%) font part d'un avis défavorable.</b>
# """
MESSAGE = """
Cette consultation au public a donné lieu à l’expression de {total_comments} contributions.
Sur ces {total_comments} contributions, {positive} ({positive_percent} %) font part d’un avis favorable au projet d’arrêté, 
{negative} ({negative_percent} %) font part d’un avis défavorable et {comments_reject} ({comments_reject_percent} %) 
sont considérées comme non pertinents.
"""


def record_handler(record: SQSRecord):
    event = record.json_body
    logger.debug(event)

    object_key_full: str = event["detail"].get("objectKey")
    bucket_name: str = event["detail"].get("bucketName")

    if not object_key_full:
        return False

    event_parse = EventParser(bucket_name, object_key_full)
    object_key = event_parse.object_key_split[-1]

    analysis_result: dict = event["detail"].get("result")
    analysis_type = event["detail"].get("analysisType")
    analysis_state = event["detail"].get("state")

    if analysis_type == "anomaly" and analysis_state == StateProcess.finish:
        # todo store message failure
        response = table.query(KeyConditionExpression=Key("fileName").eq(object_key))
        table.put_item(
            Item={
                **response["Items"][0],
                **event["detail"],
                "state": StateProcess.finish,
                "updatedAt": str(time.time()),
            }
        )
        return False

    elif analysis_type == "anomaly":
        return False

    for attempt in range(MAX_RETRIES):
        response = table.query(KeyConditionExpression=Key("fileName").eq(object_key))

        if not response["Items"]:
            logger.info(f"No items found in DB for key {object_key}")
            return False

        db_item = response["Items"][0]
        updated_at = db_item.get("updatedAt", "")
        db_results = GetResults(**db_item)
        results: GetResults | None = None
        db_instance = {}

        if analysis_type == "quantitative":
            results, db_instance = quantitative_analyser_storer_handler(
                db_results, analysis_result, **response["Items"][0]
            )

        elif analysis_type == "qualitative":
            results, db_instance = qualitative_analyser_storer_handler(
                db_results, analysis_result, **response["Items"][0]
            )

        if (
            results
            and results.state == StateProcess.process
            and len(results.results) == 3
            and sum([len(r.contents) for r in results.results]) == 5
        ):
            results.state = StateProcess.finish

        if results:
            logger.info("Results to be store", results=dict(results))
            new_updated_at = str(time.time())

            try:
                table.put_item(
                    Item={
                        **db_item,
                        **db_instance,
                        **json.loads(results.json()),
                        "updatedAt": new_updated_at,
                    },
                    ConditionExpression="attribute_not_exists(updatedAt) OR updatedAt = :prev",
                    ExpressionAttributeValues={":prev": updated_at},
                )
                logger.info(f"Résultats mis à jour avec succès pour {object_key}")

                break

            except ClientError as e:
                if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                    logger.warning(
                        f"Conflit concurrent, retry ({attempt + 1}/{MAX_RETRIES})"
                    )
                    time.sleep(0.2)
                    continue
                else:
                    logger.error(f"Erreur update_item pour {object_key}: {e}")
                    return False

    else:
        logger.error(
            f"Échec final après {MAX_RETRIES} tentatives de mise à jour pour {object_key}"
        )
        return False


def qualitative_analyser_storer_handler(
    db_results: GetResults, analysis: dict, **db_instance
) -> Tuple[GetResults, dict]:
    text = analysis["text"]
    qualitative_analysis_number = analysis["qualitativeAnalysisNumber"]
    qualitative_analysis_type = analysis["qualitativeAnalysisType"]

    title = f"Proposition {qualitative_analysis_number}"
    title_part = f"Les contributions {qualitative_analysis_type}"

    for result in db_results.results:
        if result.title == title:
            for content in result.contents:
                if content.title == title_part:
                    content.content = text
                    return db_results, db_instance

            result.contents.append(Parts(title=title_part, content=text))
            return db_results, db_instance

    db_results.results.append(
        Results(
            title=title,
            contents=[
                Parts(
                    title=title_part,
                    content=text,
                ),
            ],
        )
    )

    return db_results, db_instance


def quantitative_analyser_storer_handler(
    db_results: GetResults, analysis: dict, **db_instance
) -> Tuple[GetResults, dict]:
    current_lot = analysis["currentLot"]
    total_lot = analysis["totalLot"]
    logger.info(f"The current lot: {current_lot}/{total_lot}")
    positive = analysis["sentiments"].get("positive", [])
    negative = analysis["sentiments"].get("negative", [])
    rejected = analysis["sentiments"].get("rejected", [])
    error = analysis["sentiments"].get("error", [])

    comment_positive_cumulated = db_instance.get("commentsPositive", 0)
    comment_negative_cumulated = db_instance.get("commentsNegative", 0)
    comment_reject_cumulated = db_instance.get("commentsReject", 0)

    comments_positive = len(positive) + comment_positive_cumulated
    comments_negative = len(negative) + comment_negative_cumulated
    comments_reject = len(rejected) + len(error) + comment_reject_cumulated
    comments_process = comments_positive + comments_negative
    total_comments = comments_process + comments_reject
    logger.info("Total comments from db %s/", total_comments)
    # Pourcentages
    positive_percent = round((comments_positive / (total_comments or 1)) * 100)
    negative_percent = round((comments_negative / (total_comments or 1)) * 100)
    comments_reject_percent = round((comments_reject / (total_comments or 1)) * 100)

    title = "Résultats"

    text = MESSAGE.format(
        comments_reject=comments_reject,
        comments_reject_percent=comments_reject_percent,
        total_comments=total_comments,
        positive_percent=positive_percent,
        negative_percent=negative_percent,
        negative=comments_negative,
        positive=comments_positive,
    )

    def update_or_append(results: list[Results]) -> list[Results]:
        found = False
        new_results = []

        for r in results:
            if r.title == title:
                r.contents[0].content = text
                found = True
            new_results.append(r)

        if not found:
            new_results.append(
                Results(
                    title=title,
                    contents=[Parts(title=TITLE_SYNTH, content=text)],
                )
            )
        return new_results

    db_results.results = update_or_append(db_results.results)

    return db_results, {
        **db_instance,
        "commentsPositive": comments_positive,
        "commentsNegative": comments_negative,
        "commentsReject": comments_reject,
    }


@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    return process_partial_response(
        event=event,
        record_handler=record_handler,
        processor=processor,
        context=context,
    )
