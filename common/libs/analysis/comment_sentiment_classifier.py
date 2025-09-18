import os
import random
import time
from typing import List, Optional

from botocore.exceptions import ClientError
from langchain.chains.llm import LLMChain
from langchain_aws import ChatBedrock
from langchain_core.prompts import PromptTemplate


class CommentSentimentResponse:
    def __init__(self, is_positive: bool):
        self.is_positive = is_positive


class CommentSentimentClassifier:
    def __init__(
        self,
        profile: str = "default",
        model_ids: Optional[List[str]] = None,
        **kwargs,
    ):
        if model_ids is None:
            model_ids = [
                "mistral.mistral-large-2402-v1:0",
                "mistral.mixtral-8x7b-instruct-v0:1",
                "mistral.mistral-7b-instruct-v0:2",
            ]
        if os.getenv("AWS_PROFILE") is not None:
            profile = os.getenv("AWS_PROFILE")

        fallback_models = []
        chat = None
        for model_id in model_ids:
            # inference parameters inspired from https://cloud.google.com/vertex-ai/generative-ai/docs/prompt-gallery/samples/classification_sentiment_analysis_15
            bedrock_chat = ChatBedrock(
                # credentials_profile_name=profile,
                model_id=model_id,
                model_kwargs={"temperature": 1, "top_p": 0.95, "top_k": 40},
            )
            if not chat:
                chat = bedrock_chat
            else:
                fallback_models.append(bedrock_chat)
        fallback_models.append(chat)
        chat = chat.with_fallbacks(fallback_models * 100)
        self.map_chain = self._build_classification_chain(chat, **kwargs)

    def __call__(self, text: dict, max_retries=7) -> CommentSentimentResponse:
        is_positive = True
        retries = 0
        result = None
        while retries < max_retries:
            try:
                result = self.map_chain.invoke(text)["text"]
                if "défavorable" in result.lower() or "defavorable" in result.lower():
                    is_positive = False

                return CommentSentimentResponse(is_positive)

            except ClientError as e:
                if e.response["Error"]["Code"] != "ThrottlingException":
                    raise e

                wait_time = (2**retries) + random.uniform(0, 1)
                time.sleep(wait_time)
                retries += 1

        if result is None:
            return CommentSentimentResponse(False)

    def _build_classification_chain(self, llm, verbose=False, **_):
        map_template = """Classifie ce commentaire relatif à un article de loi comme favorable ou défavorable.
        Commentaire: {docs}
        Classification:"""
        map_prompt = PromptTemplate.from_template(map_template)
        return LLMChain(llm=llm, prompt=map_prompt, verbose=verbose)
