import concurrent.futures
import json

from aws_lambda_powertools import Logger
from libs.analysis.mistral import MistralAnalysis

from libs.analysis.comment_sentiment_classifier import (
    CommentSentimentClassifier,
    CommentSentimentResponse,
)
from libs.analysis.toxic_message_detector import (
    ToxicMessageDetector,
    ToxicMessageResponse,
)
from libs.schemas import QuantitativeAnalysisResponse
from libs.utils import send_event

logger = Logger()


class QuantitativeAnalyser:
    def __init__(self, **kw):
        self.comment_sentiment_classifier = CommentSentimentClassifier(**kw)
        self.toxic_message_detector = ToxicMessageDetector(**kw)
        self.mistral = None

    def __call__(
        self, texts: list[str], thread_number: int = 30, batch_size: int = 33, **kw
    ) -> QuantitativeAnalysisResponse:
        # executor = concurrent.futures.ThreadPoolExecutor(thread_number)
        # futures = [
        #     executor.submit(self.inference, i, texts[i : i + batch_size], **kw)
        #     for i in range(0, len(texts), batch_size)
        # ]
        # concurrent.futures.wait(futures)
        with concurrent.futures.ThreadPoolExecutor(thread_number) as executor:
            futures = [
                executor.submit(self.inference, i, texts[i : i + batch_size], **kw)
                for i in range(0, len(texts), batch_size)
            ]
            concurrent.futures.wait(futures)
        quantitative_analysis_response = QuantitativeAnalysisResponse()
        for future in futures:
            result = future.result()
            quantitative_analysis_response.rejected_comments_indexes.extend(
                result.rejected_comments_indexes
            )
            quantitative_analysis_response.positive_comments_total += (
                result.positive_comments_total
            )
            quantitative_analysis_response.negative_comments_total += (
                result.negative_comments_total
            )

        return quantitative_analysis_response

    def inference(self, _: int, texts: list[str], **kw) -> QuantitativeAnalysisResponse:
        quantitative_analysis_response: QuantitativeAnalysisResponse = (
            QuantitativeAnalysisResponse()
        )
        # current_index = first_index
        for text in texts:
            # self._callback_startinference(current_index, text)
            toxic_message_response: ToxicMessageResponse = self.toxic_message_detector(
                text, **kw
            )
            if toxic_message_response.is_toxic():
                quantitative_analysis_response.rejected_comments_indexes.append(text)
                # self._callback_endinference(current_index, toxic_message_response)
            else:
                comment_sentiment_response: CommentSentimentResponse = (
                    self.comment_sentiment_classifier({"docs": text})
                )
                if comment_sentiment_response.is_positive:
                    quantitative_analysis_response.positive_comments_total += 1
                else:
                    quantitative_analysis_response.negative_comments_total += 1
                # self._callback_endinference(
                #     current_index, toxic_message_response, comment_sentiment_response
                # )
            # current_index += 1
        return quantitative_analysis_response

    def infer_text_batch(self, batch_texts: list[str]) -> dict[str, list[str]]:
        prompt = QuantitativeAnalyser.build_prompt(batch_texts)
        self.mistral = MistralAnalysis(prompt)
        return self.mistral.batch_analyse(
            model="mistral-medium-latest", temperature=0, max_tokens=512
        )

    @staticmethod
    def build_prompt(batch: list[str]) -> str:
        prompt = """Classifie chaque commentaire relatif à un article de loi en attribuant pour chacun une étiquette parmi:
        - favorable: si le commentaire soutient ou approuve l'article de loi.
        - défavorable: s'il exprime un désaccord ou une opposition.
        - non retenu: s’il est hors sujet, vide, insultant ou sans contenu utile.

        Réponds UNIQUEMENT au format suivant (pas d'explications):
        [1] favorable
        [2] défavorable
        [3] non retenu"""
        prompt += "\n\nCommentaires :\n"
        for i, comment in enumerate(batch):
            prompt += f"[{i + 1}] {comment.strip()}\n"
        return prompt

    # Not used
    def infer_text(self, text: str, **kw):
        toxic_message_response: ToxicMessageResponse = self.toxic_message_detector(
            text, **kw
        )
        if toxic_message_response.is_toxic():
            return "toxic"

        comment_sentiment_response: CommentSentimentResponse = (
            self.comment_sentiment_classifier(text)
        )
        if comment_sentiment_response.is_positive:
            return "positive"

        return "negative"

    @staticmethod
    def _callback_start_inference(index, value):
        logger.info(f"start inference for index: {index} and value: {value[0:50]}...")

    @staticmethod
    def _callback_end_inference(
        index,
        toxic_message_response: ToxicMessageResponse,
        comment_sentiment_response: CommentSentimentResponse = None,
    ):
        message: str = (
            f"Element at index {index} is {'not' if not toxic_message_response.is_toxic() else ''} toxic. "
        )
        if comment_sentiment_response:
            message += f"Sentiment classification returned {'positive' if comment_sentiment_response.is_positive else 'negative'}."
        if toxic_message_response.is_toxic():
            logger.info(f"Scores: {toxic_message_response}")

    @staticmethod
    def _send_toxic_event(text: str, identifier: str):
        base_evt = {
            "Source": "ia-nlp.quantitative-analysis",
            "DetailType": "*.analysis.storer",
            "Detail": json.dumps({"text": text, "id": identifier, "type": "toxic"}),
        }
        send_event([base_evt])

    @staticmethod
    def _send_event(text: str, identifier: str):
        base_evt = {
            "Source": "ia-nlp.quantitative-analysis",
            "DetailType": "*.analysis.storer",
            "Detail": json.dumps({"text": text, "id": identifier, "type": "toxic"}),
        }
        send_event([base_evt])
