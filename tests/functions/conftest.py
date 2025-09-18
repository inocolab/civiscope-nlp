import os

from unittest import mock
import pytest


def lambda_context():
    class LambdaContext:
        def __init__(self):
            self.function_name = "test-func"
            self.memory_limit_in_mb = 128
            self.invoked_function_arn = (
                "arn:aws:lambda:eu-west-1:809313241234:function:test-func"
            )
            self.aws_request_id = "52fdfc07-2182-154f-163f-5f0f9a621d72"

        def get_remaining_time_in_millis(self) -> int:
            return 1000

    return LambdaContext()


@pytest.fixture(scope="module", name="mock_settings_env_vars", autouse=True)
def mock_settings_env_vars():
    """
    Returns: a dictionary that mocks the environment variables.
    """
    with mock.patch.dict(
        os.environ,
        {
            "RESULT_IA_TABLE": "test-result-ia-table",
            "CSV_IMPORT_BUCKET_NAME": "csv-data-import",
        },
    ):
        yield


@pytest.fixture()
def apigw_event():
    """Generates API GW Event"""

    return {
        "body": "",
        "headers": {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
            "Cache-Control": "max-age=0",
            "Connection": "keep-alive",
            "Host": "127.0.0.1:3000",
            "Sec-Ch-Ua": '"Google Chrome";v="105", "Not)A;Brand";v="8", "Chromium";v="105"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Linux"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/105.0.0.0 Safari/537.36",
            "X-Forwarded-Port": "3000",
            "X-Forwarded-Proto": "http",
        },
        "httpMethod": "GET",
        "isBase64Encoded": False,
        "multiValueHeaders": {
            "Accept": [
                "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9"
            ],
            "Accept-Encoding": ["gzip, deflate, br"],
            "Accept-Language": ["pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7"],
            "Cache-Control": ["max-age=0"],
            "Connection": ["keep-alive"],
            "Host": ["127.0.0.1:3000"],
            "Sec-Ch-Ua": [
                '"Google Chrome";v="105", "Not)A;Brand";v="8", "Chromium";v="105"'
            ],
            "Sec-Ch-Ua-Mobile": ["?0"],
            "Sec-Ch-Ua-Platform": ['"Linux"'],
            "Sec-Fetch-Dest": ["document"],
            "Sec-Fetch-Mode": ["navigate"],
            "Sec-Fetch-Site": ["none"],
            "Sec-Fetch-User": ["?1"],
            "Upgrade-Insecure-Requests": ["1"],
            "User-Agent": [
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/105.0.0.0 Safari/537.36"
            ],
            "X-Forwarded-Port": ["3000"],
            "X-Forwarded-Proto": ["http"],
        },
        "multiValueQueryStringParameters": {"fileName": ["Question courte DEG.csv"]},
        "path": "/preSignedUrl",
        "pathParameters": "",
        "queryStringParameters": {"fileName": "Question courte DEG.csv"},
        "requestContext": {
            "accountId": "123456789012",
            "apiId": "1234567890",
            "domainName": "127.0.0.1:3000",
            "extendedRequestId": "",
            "httpMethod": "GET",
            "identity": {
                "accountId": "",
                "apiKey": "",
                "caller": "",
                "cognitoAuthenticationProvider": "",
                "cognitoAuthenticationType": "",
                "cognitoIdentityPoolId": "",
                "sourceIp": "127.0.0.1",
                "user": "",
                "userAgent": "Custom User Agent String",
                "userArn": "",
            },
            "path": "/preSignedUrl",
            "protocol": "HTTP/1.1",
            "requestId": "a3590457-cac2-4f10-8fc9-e47114bf7c62",
            "requestTime": "02/Feb/2023:11:45:26 +0000",
            "requestTimeEpoch": 1675338326,
            "resourceId": "123456",
            "resourcePath": "/preSignedUrl",
            "stage": "Prod",
        },
        "resource": "/preSignedUrl",
        "stageVariables": "",
        "version": "1.0",
    }


@pytest.fixture()
def sqs_event_csv_parser():
    """Generates SQS EventBridge Event"""

    return {
        "Records": [
            {
                "messageId": "41b87011-c839-4b7c-bdde-71aa49203e79",
                "receiptHandle": "AQEBq+94p",
                "body": '{"version":"0","id":"66c02252-d32d-2499-760a-d0506971bcb0","detail-type":"Object Created","Source":"aws.s3","account":"580117160727","time":"2024-03-31T00:43:22Z","region":"eu-west-3","resources":[],"detail":{"object": {"key": "source/2024-07-05 08:40:32/forum_csv_article3208_iso-8859-1_2025-07-31.csv"}, "bucket": {"name": "csv-data-import"}}}',
                "attributes": {
                    "ApproximateReceiveCount": "1",
                    "AWSTraceHeader": "Root=1-6608b1a5-3c997d0c47cc94c21722c0cc;Parent=598585a08e6c6b98;Sampled=1;Lineage=dfaeb09d:0",
                    "SentTimestamp": "1711845802446",
                    "SenderId": "AIDAJ2E4ZHTZPIG4AM4I6",
                    "ApproximateFirstReceiveTimestamp": "1711845802452",
                },
                "messageAttributes": {},
                "md5OfBody": "18a9ad10dc6c2f414253f4b9677b8fe7",
                "eventSource": "aws:sqs",
                "eventSourceARN": "arn:aws:s3:eu-west-3:",
                "awsRegion": "eu-west-1",
            }
        ]
    }


@pytest.fixture()
def sqs_event_analysis():
    """Generates SQS EventBridge Event"""

    return {
        "Records": [
            {
                "messageId": "41b87011-c839-4b7c-bdde-71aa49203e79",
                "receiptHandle": "AQEBq+94p",
                "body": '{"detail-type":"","source":"","time":"2024-03-31T00:43:22Z","region":"eu-west-3","resources":[],"detail":{"bucketName":"csv-data-import", "objectKey":"target/2024-07-05 08:40:32/data.csv", "qualitativeAnalysisNumber":2, "quantitativeAnalysisNumber":1}}',
                "attributes": {
                    "ApproximateReceiveCount": "1",
                    "AWSTraceHeader": "Root=1-6608b1a5-3c997d0c47cc94c21722c0cc;Parent=598585a08e6c6b98;Sampled=1;Lineage=dfaeb09d:0",
                    "SentTimestamp": "1711845802446",
                    "SenderId": "AIDAJ2E4ZHTZPIG4AM4I6",
                    "ApproximateFirstReceiveTimestamp": "1711845802452",
                },
                "messageAttributes": {},
                "md5OfBody": "18a9ad10dc6c2f414253f4b9677b8fe7",
                "eventSource": "aws:sqs",
                "eventSourceARN": "arn:aws:s3:eu-west-3:",
                "awsRegion": "eu-west-1",
            }
        ]
    }


@pytest.fixture()
def sqs_event_analysis_storer_qualitative():
    """Generates SQS EventBridge Event"""

    return {
        "Records": [
            {
                "messageId": "41b87011-c839-4b7c-bdde-71aa49203e79",
                "receiptHandle": "AQEBq+94p",
                "body": '{"detail-type":"","source":"","time":"2024-03-31T00:43:22Z","region":"eu-west-3","resources":[],"detail":{"bucketName":"csv-data-import", "objectKey":"target/2024-07-05 08:40:32/data.csv", "result":"", "analysisType":""}}',
                "attributes": {
                    "ApproximateReceiveCount": "1",
                    "AWSTraceHeader": "Root=1-6608b1a5-3c997d0c47cc94c21722c0cc;Parent=598585a08e6c6b98;Sampled=1;Lineage=dfaeb09d:0",
                    "SentTimestamp": "1711845802446",
                    "SenderId": "AIDAJ2E4ZHTZPIG4AM4I6",
                    "ApproximateFirstReceiveTimestamp": "1711845802452",
                },
                "messageAttributes": {},
                "md5OfBody": "18a9ad10dc6c2f414253f4b9677b8fe7",
                "eventSource": "aws:sqs",
                "eventSourceARN": "arn:aws:s3:eu-west-3:",
                "awsRegion": "eu-west-1",
            }
        ]
    }


@pytest.fixture()
def sqs_event_analysis_storer_quantitative():
    """Generates SQS EventBridge Event"""

    return {
        "Records": [
            {
                "messageId": "41b87011-c839-4b7c-bdde-71aa49203e79",
                "receiptHandle": "AQEBq+94p",
                "body": '{"detail-type":"","source":"","time":"2024-03-31T00:43:22Z","region":"eu-west-3","resources":[],"detail":{"bucketName":"csv-data-import", "objectKey":"target/2024-07-05 08:40:32/data.csv", "result":"", "analysisType":""}}',
                "attributes": {
                    "ApproximateReceiveCount": "1",
                    "AWSTraceHeader": "Root=1-6608b1a5-3c997d0c47cc94c21722c0cc;Parent=598585a08e6c6b98;Sampled=1;Lineage=dfaeb09d:0",
                    "SentTimestamp": "1711845802446",
                    "SenderId": "AIDAJ2E4ZHTZPIG4AM4I6",
                    "ApproximateFirstReceiveTimestamp": "1711845802452",
                },
                "messageAttributes": {},
                "md5OfBody": "18a9ad10dc6c2f414253f4b9677b8fe7",
                "eventSource": "aws:sqs",
                "eventSourceARN": "arn:aws:s3:eu-west-3:",
                "awsRegion": "eu-west-1",
            }
        ]
    }
