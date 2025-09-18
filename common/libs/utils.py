import json
import textwrap
import hashlib

from datetime import datetime, timezone
from typing import Optional

import boto3
from libs.schemas.analysis_response import AnalysisType

logger = None
s3_client = boto3.client("s3")
event_client = boto3.client("events")

try:
    from aws_lambda_powertools import Logger

    logger = Logger()
except ImportError:
    logger = None


def send_event(events: list):
    return event_client.put_events(Entries=events)


def wrap_chunk_text(text: str, max_length: int):
    """Divise un long texte en morceaux compatibles avec Bedrock."""
    return textwrap.wrap(
        text, max_length, break_long_words=False, break_on_hyphens=False
    )


def get_chunks(lst, chunk_size=5):
    for i in range(0, len(lst), chunk_size):
        yield lst[i : i + chunk_size]


def is_add_event_to_list(event, event_list, max_size_kb=256):
    """
    check if event must be added to event_list if the size of the payload is less than max_size_kb.
    Args:
    - event (dict): Event to be checked.
    - event_list (list): Event list to be checked.
    - max_size_kb (int): the max size in KB (default 256 KB).

    Returns:
    - bool: True or False if event must be added .
    """
    event_json = json.dumps(event)
    event_size_bytes = len(event_json.encode("utf-8"))

    total_size_bytes = sum(len(json.dumps(e).encode("utf-8")) for e in event_list)

    if total_size_bytes + event_size_bytes <= max_size_kb * 1024:
        return True

    return False


def send_anomaly_event(**extra):
    base_evt = {
        "Source": extra.pop("source", ""),
        "DetailType": "*.anomalies.storer",
        "Detail": json.dumps({"analysisType": "anomaly", **extra}),
    }
    if logger:
        logger.info("Sending anomaly event", evt=base_evt)

    send_event([base_evt])


def send_analysis(
    bucket_name: str,
    object_key: str,
    /,
    detail_type: str,
    source: str,
    *,
    qualitative_analysis_number=None,
    quantitative_analysis_number=None,
    result: dict = None,
    analysis_type: AnalysisType = None,
    **extra,
):
    evt = {
        "bucketName": bucket_name,
        "objectKey": object_key,
    }

    if qualitative_analysis_number is not None:
        evt["qualitativeAnalysisNumber"] = qualitative_analysis_number
    if quantitative_analysis_number is not None:
        evt["quantitativeAnalysisNumber"] = quantitative_analysis_number
    if result is not None and analysis_type is not None:
        evt["result"] = result
        evt["analysisType"] = analysis_type

    event_send = {
        "Source": source,
        "DetailType": detail_type,
        "Detail": json.dumps({**evt, **extra}),
    }

    if logger:
        logger.info("Sending analysis event", evt=event_send)
    else:
        print("Sending analysis event", event_send)

    return send_event([event_send])


class EventParser:
    def __init__(self, bucket_name, object_key):
        self.bucket_name = bucket_name
        self.object_key = object_key
        self.object_key_split: list = object_key.split("/")

        self.object_key_date_parse: Optional[datetime] = None
        self.object_key_date = self.object_key_split[-2]
        self.object_key_file = self.object_key_split[-1]
        self.object_folder_str = "/".join(
            self.object_key_split[: len(self.object_key_split) - 1]
        )

    def download_file_parser(self) -> str:
        # self.object_key_file: str = self.object_key_split[-1]
        # self.object_key_date: str = self.object_key_split[-2]
        self.object_key_date_parse: datetime = datetime.fromtimestamp(
            int(datetime.now(timezone.utc).timestamp()), timezone.utc
        )

        destination_key = f"/tmp/{self.object_key_file}"
        if not self.bucket_name or not self.object_key:
            return ""

        s3_client.download_file(self.bucket_name, self.object_key, destination_key)

        return destination_key


def list_s3_objects(bucket_name, folder, continuation_token=None, max_keys=1000):
    next_token = None
    extra_args = {}
    if continuation_token is not None:
        extra_args["ContinuationToken"] = continuation_token
    response = s3_client.list_objects_v2(
        Bucket=bucket_name,
        Prefix=folder,
        MaxKeys=max_keys,
        **extra_args,
    )
    key_count = response.get("KeyCount", 0)
    contents = response.get("Contents", [])

    if response.get("IsTruncated"):
        next_token = response.get("NextContinuationToken")

    return [c["Key"] for c in contents], next_token, key_count


def paginate_s3_objects(*args, max_keys=None, **kwargs):
    keys = []
    token = None
    while True:
        keys_retrieve, next_token, _ = list_s3_objects(
            *args, max_keys=max_keys, continuation_token=token, **kwargs
        )

        keys.extend(keys_retrieve)

        # Arrêter si nous n'avons pas de token pour la prochaine itération
        if next_token is None:
            break

        token = next_token

    return keys


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()
