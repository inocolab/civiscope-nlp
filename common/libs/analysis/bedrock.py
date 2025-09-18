import json
import os

import boto3

bedrock_client = boto3.client("bedrock-runtime", region_name="eu-west-1")
MODEL_ID = os.getenv("MODEL_ID", "mistral.mistral-large-2402-v1:0")
MAX_TOKENS = os.getenv("MAX_TOKENS", 8192)
TOP_P = os.getenv("TOP_P", 0.1)
TOP_K = os.getenv("TOP_K", 50)
TEMPERATURE = os.getenv("TEMPERATURE", 0.7)


try:
    response = bedrock_client.list_foundation_models()
    print("Modèles disponibles :", [model["modelId"] for model in response["models"]])
except Exception as e:
    print("Erreur d'accès à Bedrock :", e)


class BedrockAnalysis:
    def __init__(self, prompt: str):
        self.prompt = prompt

    def __call__(self, **kwargs):
        """Envoie le texte à Bedrock pour le résumer."""

        payload = {
            "prompt": self.prompt.format(**kwargs),
            "max_tokens": MAX_TOKENS,
            "temperature": TEMPERATURE,
            "top_p": TOP_P,
            "top_k": TOP_K,
        }
        print("Payload envoyé à Bedrock :", payload)
        response = bedrock_client.invoke_model(
            modelId=MODEL_ID,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(payload),
        )

        response_body = json.loads(response["body"].read())

        return (
            response_body["outputs"][0].get("text")
            if "outputs" in response_body and len(response_body["outputs"]) > 0
            else None
        )
