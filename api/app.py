import os
import uuid
from datetime import datetime, timezone
from typing import List, Optional

import boto3
from aws_lambda_powertools import Logger, Tracer
from aws_lambda_powertools.event_handler import APIGatewayRestResolver, CORSConfig
from aws_lambda_powertools.event_handler.openapi.params import Header, Query
from aws_lambda_powertools.logging import correlation_paths

from aws_lambda_powertools.shared.types import Annotated
from aws_lambda_powertools.utilities.typing import LambdaContext
from boto3.dynamodb.conditions import Key, Attr
from botocore.config import Config
from inflection import underscore
from libs.schemas import GetPresignedUrl, GetResults
from libs.utils import hash_api_key

cors_config = CORSConfig(
    allow_origin="*",
)

app = APIGatewayRestResolver(enable_validation=True, cors=cors_config)
app.enable_swagger(
    title="IA NLP serverless API documentation",
    description="API documentation du POC Ministère de l'Écologie",
    # servers=[Server(url="https://z7v14xoxcf.execute-api.eu-west-1.amazonaws.com/api")],
)

tracer = Tracer()
logger = Logger("API")
# metrics = Metrics()
s3_config = Config(
    region_name="eu-west-3",
    signature_version="v4",
    retries={"max_attempts": 10, "mode": "standard"},
)
s3_client = boto3.client("s3", config=s3_config)
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["RESULT_IA_TABLE"])


@app.get(
    "/results",
    summary="Résultats des analyses",
    description="Avec cette API nous pouvons récupérer à la fois les résultats d'une analyse avec le nom du fichier et également l'historique des résultats",
    tags=["IA Generative"],
    cors=True,
)
@tracer.capture_method
def get_results(
    api_key: Annotated[str, Header(alias="x-api-key")],
    file_name: Annotated[Optional[str], Query(min_length=1, alias="fileName")] = None,
) -> GetResults | List[GetResults]:
    hashed_api_key = hash_api_key(api_key)
    if file_name is None:
        response = table.scan(
            FilterExpression=Key("hashedApiKey").eq(hashed_api_key)
            # ProjectionExpression="fileName, date, #s",
            # ExpressionAttributeNames={"#s": "state"},
        )
        return [GetResults(**item) for item in response["Items"] if response["Items"]]

    response = table.query(
        KeyConditionExpression=Key("fileName").eq(file_name),
        FilterExpression=Attr("hashedApiKey").eq(hashed_api_key),
    )
    return GetResults(**response["Items"][0]) if response["Items"] else {}


@app.get(
    "/preSignedUrl",
    summary="Recupére l'url pre-signé pour télécharger un fichier sur le server",
    description="",
    tags=["Initialisation"],
    cors=True,
)
@tracer.capture_method
def generate_pre_signed_url(
    api_key: Annotated[str, Header(alias="x-api-key")],
    file_name: Annotated[str, Query(min_length=1, alias="fileName")],
) -> GetPresignedUrl:
    file_rename = f'{uuid.uuid4()}-{underscore(file_name).replace(" ", "_")}'
    hashed_api_key = hash_api_key(api_key=api_key)
    custom_fields = {"x-amz-meta-apikey": hashed_api_key}

    policy_conditions = [["starts-with", "$x-amz-meta-apikey", ""]]

    url = s3_client.generate_presigned_post(
        os.environ["CSV_IMPORT_BUCKET_NAME"],
        f"source/{int(datetime.now(timezone.utc).timestamp())}/{file_rename}",
        Fields=custom_fields,
        Conditions=policy_conditions,
    )

    # generate_presigned_url(
    #     "put_object",
    #     Params={"Bucket": os.environ["CSV_DATA_IMPORT_BUCKET"]},
    #     HttpMethod="PUT",
    # )
    logger.debug("url", url=url)
    return GetPresignedUrl(preSignedUrl=url, fileName=file_rename)
    # return {"preSignedUrl": url, "fileName": file_rename}


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_REST)
# @tracer.capture_lambda_handler
# ensures metrics are flushed upon request completion/failure and capturing ColdStart metric
# @metrics.log_metrics(capture_cold_start_metric=True)
def lambda_handler(event: dict, context: LambdaContext) -> dict:
    return app.resolve(event, context)
