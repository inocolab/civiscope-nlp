import os

from aws_lambda_powertools import Logger
from mistralai import Mistral

logger = Logger()
MISTRAL_MODEL_ID = os.getenv("MISTRAL_MODEL_ID", "codestral-latest")


class MistralAnalysis:
    _instance = None

    def __new__(cls, prompt: str):
        if cls._instance is None:
            cls._instance = super(MistralAnalysis, cls).__new__(cls)
        return cls._instance

    def __init__(self, prompt: str):
        self.prompt = prompt
        self.api_key = os.getenv("MISTRAL_API_KEY")

        if not self.api_key:
            raise ValueError("MISTRAL_API_KEY environment variable undefined")

        self.client = Mistral(api_key=self.api_key)

    def analyse(self, **kwargs) -> str:
        """
        Envoie une requête à l'API Mistral AI pour le résumé.
        """
        logger.info(
            f"Analyse with mistral for prompt {self.prompt} and kwargs {kwargs}"
        )
        response = self.client.chat.complete(
            model=MISTRAL_MODEL_ID,
            messages=[
                {
                    "role": "user",
                    "content": self.prompt.format(**kwargs),
                }
            ],
            temperature=0.7,
            max_tokens=1024,
        )

        result = response.choices[0].message.content

        return result

    def batch_analyse(
        self, model: str = MISTRAL_MODEL_ID, **kwargs
    ) -> dict[str, list[str]]:
        """
        Envoie une requête à l'API Mistral AI pour le résumé.
        """
        logger.info(
            f"Analyse with mistral for prompt {self.prompt} and kwargs {kwargs}"
        )
        response = self.client.chat.complete(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "Tu es un assistant chargé de classer des commentaires issus d'une consultation publique.",
                },
                {
                    "role": "user",
                    "content": self.prompt,
                },
            ],
            temperature=kwargs.get("temperature", 0.7),
            max_tokens=kwargs.get("max_tokens", 1024),
        )

        reply = response.choices[0].message.content

        # Extraire les réponses
        results = {"positive": [], "negative": [], "rejected": [], "error": []}

        for idx, line in enumerate(reply.splitlines()):
            if line.strip().startswith("["):
                try:
                    _, label = line.strip().split("]", 1)
                    label_clean = label.strip().lower()

                    if "défavorable" in label_clean:
                        results["negative"].append(label_clean)
                    elif "favorable" in label_clean:
                        results["positive"].append(label_clean)
                    elif "non retenu" in label_clean or "non_retenu" in label_clean:
                        results["rejected"].append(label_clean)
                    else:
                        results["error"].append(label_clean)
                except Exception as e:
                    logger.warning(f"Erreur d'analyse ligne {idx}: {line}")
                    results["error"].append(line.strip())

        logger.info("Résultats classés : %s", results)
        return results
