import random
import time

from aws_lambda_powertools import Logger
from botocore.exceptions import ClientError
from libs.analysis.sagemaker_endpoint import SagemakerEndpoint
from libs.schemas.get_results_response import StateProcess
from libs.utils import send_anomaly_event
from pydantic import BaseModel, Field

logger = Logger()


class ToxicMessageResponse(BaseModel):
    label: str = Field(default="")
    score: float = Field(default=0.0)
    anomaly: bool = Field(default=False)

    def is_toxic(self):
        return self.score > 0.5 or self.anomaly


class ToxicMessageDetector:
    def __init__(self, **_):
        sagemaker_endpoint = SagemakerEndpoint()
        self.classifier = sagemaker_endpoint.get_predictor(
            "huggingface-pytorch-inference-2024-07-05-15-23-12-631"
        )

    def __call__(self, text: str, max_retries=4, tensor_size=512, **kwargs):
        result = {"anomaly": True}
        retries = 0
        as_result = False

        if len(text) > tensor_size:
            text = text[:tensor_size]

        while retries < max_retries and not as_result:
            try:
                result = self.classifier.predict(
                    {
                        "inputs": {
                            "text": text,
                        }
                    }
                )
                as_result = True

            except ClientError as e:
                if e.response["Error"]["Code"] != "ThrottlingException":
                    raise e

                wait_time = (2**retries) + random.uniform(0, 1)
                time.sleep(wait_time)
                retries += 1

            except Exception as e:
                if hasattr(e, "response"):
                    logger.error(e.response)
                else:
                    logger.error("ERROR ", err=e)

                send_anomaly_event(
                    text=text,
                    error=e.response if hasattr(e, "response") else {"error": str(e)},
                    **kwargs,
                )

        return ToxicMessageResponse(**result)
