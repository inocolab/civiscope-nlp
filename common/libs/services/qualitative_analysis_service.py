import os

from mistralai import Mistral

from libs.decorators.time_it_decorator import time_it
from libs.enum.qualitative_analysis_type import QualitativeAnalysisType


class QualitativeAnalysisService:
    def __init__(
        self,
        data_list: list[str],
        sentiment: QualitativeAnalysisType,
        summary_type: str,
        mistral_client: Mistral | None = None,
        model: str = "mistral-small-latest",
    ):
        self.data_list = data_list
        self.sentiment = sentiment
        self.summary_type = summary_type
        if mistral_client is None:
            mistral_client = Mistral(api_key=os.getenv("MISTRAL_API_KEY"))
        self.mistral_client = mistral_client
        self.model = model

    @time_it
    def analyse(self) -> str:
        if not self.data_list:
            return "Aucun commentaire fourni."
        prompt = (
            self.build_cluster_summary_prompt()
            if self.summary_type == "cluster"
            else self.build_final_summary_prompt()
        )
        response = self.mistral_client.chat.complete(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Tu es un agent du ministère de la transition écologique, "
                        "chargé de produire un rapport synthétique à partir de commentaires citoyens."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=2048,
        )

        return response.choices[0].message.content.strip()

    def build_cluster_summary_prompt(self) -> str:
        """
        Prompt minimaliste et explicite pour résumer un cluster de commentaires exprimant un seul type d'opinion.
        """
        sentiment_clause = f"exprimant une opinion {self.sentiment.value}"

        disclaimer = (
            "\nCes commentaires partagent une même orientation. "
            "Ne tire aucune conclusion générale, ne parle ni de majorité ni de tendance globale. "
            "Limite-toi à synthétiser les arguments de ce groupe uniquement."
        )

        return (
            "Voici des commentaires citoyens"
            + sentiment_clause
            + " :\n"
            + "\n".join(f"- {c}" for c in self.data_list)
            + disclaimer
            + "\n\nRédige un paragraphe synthétique en français, neutre et professionnel. "
            "N’utilise pas de liste, ne reformule pas chaque point séparément, ne dis pas qu’il s’agit d’un résumé."
        )

    def build_final_summary_prompt(self) -> str:
        """
        Construit un prompt pour résumer un ensemble de résumés de clusters exprimant
        exclusivement un seul type de sentiment (favorable ou défavorable), sans extrapoler à l’ensemble des contributions.
        """

        sentiment_intro = {
            "favorable": (
                "Les arguments favorables à l’article de loi sont présentés dans les résumés suivants. "
                "Tu dois produire un résumé final des avis favorables exprimés par les citoyens."
            ),
            "defavorable": (
                "Les arguments défavorables à l’article de loi sont regroupés dans les résumés suivants. "
                "Tu dois produire un résumé final des avis défavorables exprimés par les citoyens."
            ),
        }.get(
            self.sentiment.value,
            "Les résumés suivants synthétisent des contributions exprimées lors de la consultation. "
            "Tu dois en faire une synthèse claire sans interpréter l’opinion globale.",
        )

        clarification = (
            "\nNe conclus pas sur l’ensemble des contributions. "
            "N’évoque pas de majorité ni de consensus. "
            "Reste strictement dans le cadre des avis fournis."
        )

        formatted = "\n\n".join(
            f"Résumé {i + 1} : {summary}" for i, summary in enumerate(self.data_list)
        )

        instructions = (
            "\n\nRédige un seul paragraphe synthétique, clair, fluide et neutre en français."
            "N’utilise pas de listes ni de citations. "
            "N'utilise aucun formatage (pas de gras, italique ou caractères spéciaux). "
            "N’introduis pas ton texte par une formule générique."
            "La synthèse finale ne doit pas dépasser 300 mots."
            f"Commence par 'Les arguments {self.sentiment.value} à l'article de loi...'"
        )

        return (
            "Tu es un agent du ministère de la Transition écologique. "
            "Tu rédiges une synthèse finale destinée à un rapport officiel, à partir d’un ensemble de résumés thématiques.\n\n"
            f"{sentiment_intro}{clarification}\n\n"
            "Voici les résumés à prendre en compte :\n\n"
            f"{formatted}{instructions}"
        )
