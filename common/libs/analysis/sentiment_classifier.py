import asyncio
import os

from mistralai import Mistral
from aws_lambda_powertools import Logger

from libs.decorators.time_it_decorator import time_it

logger = Logger(level="INFO")


class SentimentClassifier:
    BATCH_SIZE = 50

    def __init__(self, mistral_client: Mistral | None = None):
        if mistral_client is None:
            mistral_client = Mistral(api_key=os.getenv("MISTRAL_API_KEY"))
        self.mistral_client = mistral_client
        self.semaphore = asyncio.Semaphore(3)

    @time_it
    async def classify(self, comments: list[str]) -> dict[str, list[str]]:
        comment_batches = [
            (i, comments[i : i + self.BATCH_SIZE])
            for i in range(0, len(comments), self.BATCH_SIZE)
        ]

        tasks = [
            self.classify_comments(batch, start_idx)
            for start_idx, batch in comment_batches
        ]
        all_results = await asyncio.gather(*tasks)
        all_results.sort(key=lambda x: x[0])
        labels = []
        for _, batch_labels in all_results:
            labels.extend(batch_labels)

        output = {"positive": [], "negative": [], "rejected": []}
        for comment, label in zip(comments, labels):
            if label == "favorable":
                output["positive"].append(comment)
            elif label == "défavorable":
                output["negative"].append(comment)
            else:
                output["rejected"].append(comment)

        logger.info(f"Favorable commentaires : {len(output.get('positive', []))}")
        logger.info(f"Defavorable commentaires : {len(output.get('negative', []))}")
        logger.info(f"Non retenus : {len(output.get('rejected', []))}")
        return output

    async def classify_comments(
        self, batch: list[str], start_index: int
    ) -> tuple[int, list[str]]:
        async with self.semaphore:
            logger.info(f"Start index {start_index}")
            prompt = self.build_prompt(batch)
            response_stream = await self.mistral_client.chat.stream_async(
                model="mistral-small-latest",
                messages=[
                    {
                        "role": "system",
                        "content": "Tu es un assistant chargé de classer des commentaires issus d'une consultation publique.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0,
                max_tokens=512,
            )

            # Extraire les réponses
            collected = ""
            async for chunk in response_stream:
                if chunk.data.choices[0].delta.content:
                    collected += chunk.data.choices[0].delta.content

            # Parser les résultats ligne par ligne
            results = []
            for line in collected.strip().splitlines():
                if line.strip().startswith("["):
                    try:
                        _, label = line.split("]", 1)
                        results.append(label.strip().lower())
                    except:
                        results.append("erreur")

            logger.info(f"✅ Batch {start_index} terminé ({len(results)} résultats)")
            return start_index, results

    @staticmethod
    def build_prompt(batch_of_comments: list[str]) -> str:
        prompt = """Classifie chaque commentaire relatif à un article de loi en attribuant pour chacun une étiquette parmi:
        - favorable: si le commentaire soutient ou approuve l'article de loi.
        - défavorable: s'il exprime un désaccord ou une opposition.

        Réponds UNIQUEMENT au format suivant (pas d'explications):
        [1] favorable
        [2] défavorable"""
        prompt += "\n\nCommentaires :\n"

        for i, comment in enumerate(batch_of_comments):
            prompt += f"[{i + 1}] {comment.strip()}\n"
        return prompt
