import json
import os

import boto3
from moto import mock_aws

from api import app
from tests.functions.conftest import lambda_context


@mock_aws
def test_lambda_handler(apigw_event):
    bucket_name = os.getenv("CSV_IMPORT_BUCKET_NAME")
    object_key = "question_courte_deg.csv"

    conn = boto3.resource("s3", region_name="eu-west-3")
    # We need to create the bucket since this is all in Moto's 'virtual' AWS account
    conn.create_bucket(
        Bucket=bucket_name,
        CreateBucketConfiguration={"LocationConstraint": "eu-west-3"},
    )

    ret = app.lambda_handler(apigw_event, lambda_context())
    data = json.loads(ret["body"])

    assert ret["statusCode"] == 200
    assert "preSignedUrl" in ret["body"]
    assert data["fileName"] == "question_courte_deg.csv"
