import os
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key
from dateutil import parser
from libs.analysis.quantitative_analyser import QuantitativeAnalyser
from moto import mock_aws

# from quantitative_analysis import app
# from tests.functions.conftest import lambda_context


@mock_aws
def test_lambda_quantitative_analysis(sqs_event_analysis):
    # bucket_name = os.getenv("CSV_IMPORT_BUCKET_NAME")
    # object_key = "target/2024-07-05 08:40:32/data.csv"
    # object_key_split: list = object_key.split("/")
    # object_key_file: str = object_key_split[-1]
    # object_key_date: str = object_key_split[-2]
    #
    # mock_s3_resource = boto3.resource("s3", region_name="eu-west-3")
    # mock_dynamodb = boto3.resource("dynamodb")
    # mock_table = mock_dynamodb.Table(os.environ["RESULT_IA_TABLE"])
    #
    # mock_s3_resource.create_bucket(
    #     Bucket=bucket_name,
    #     CreateBucketConfiguration={"LocationConstraint": "eu-west-3"},
    # )
    # mock_s3_client = boto3.client("s3", region_name="eu-west-3")
    #
    # mock_dynamodb.create_table(
    #     TableName=os.environ["RESULT_IA_TABLE"],
    #     AttributeDefinitions=[
    #         {"AttributeName": "fileName", "AttributeType": "S"},
    #         {"AttributeName": "date", "AttributeType": "N"},
    #     ],
    #     KeySchema=[
    #         {"AttributeName": "fileName", "KeyType": "HASH"},
    #         {"AttributeName": "date", "KeyType": "RANGE"},
    #     ],
    #     BillingMode="PAY_PER_REQUEST",
    # )
    # dir_path = os.path.dirname(os.path.realpath(__file__))
    # mock_s3_client.upload_file(
    #     f"{dir_path}/data_csv/{object_key_file}", bucket_name, object_key
    # )
    #
    # app.lambda_handler(sqs_event_analysis, lambda_context())
    data = [
        "Clôtures - textes abscons. Les textes, arrêtés ou présentation, sont tout aussi abscons l'un que l'autre. On ne voit pas plus après lecture où est la vraie finalité. Le fait que le conseil de la chasse et de la faune sauvage soit le seul organisme officiellement consulté et qu'il ait donné un avis favorable à l'unanimité laisse le citoyen non chasseur, la majorité, plus que suspicieux. "
    ]
    quantitative_analyser: QuantitativeAnalyser = QuantitativeAnalyser()
    quantitative_analysis_response = quantitative_analyser(data)
    # body = (
    #     mock_s3_resource.Object(
    #         bucket_name, f"target/{object_key_date}/{object_key_file}"
    #     )
    #     .get()["Body"]
    #     .read()
    #     .decode("utf-8")
    # )
    # response = mock_table.query(
    #     KeyConditionExpression=Key("fileName").eq(object_key_file)
    # )
    #
    # assert body is not None
    # assert response["Items"][0].get("fileName") == object_key_file
