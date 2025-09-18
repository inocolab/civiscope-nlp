import json
import unittest
from unittest.mock import MagicMock, patch

from common.libs.analysis.bedrock import BedrockAnalysis


class TestBedrockAnalysis(unittest.TestCase):
    @patch("common.libs.analysis.bedrock.bedrock_client")
    def test_bedrock_analysis(self, mock_bedrock_client):
        # Préparer la réponse simulée de l'API Bedrock
        mock_response = MagicMock()
        mock_response["body"].read.return_value = json.dumps(
            {"outputs": [{"text": "Résumé du texte"}]}
        )
        mock_bedrock_client.invoke_model.return_value = mock_response

        # Créer une instance de BedrockAnalysis
        prompt = "Voici un texte à résumer : {text}"
        bedrock_analysis = BedrockAnalysis(prompt)

        # Appeler l'instance avec des arguments
        result = bedrock_analysis(text="Ceci est un exemple de texte.")

        # Vérifier que l'API Bedrock a été appelée avec les bons paramètres
        mock_bedrock_client.invoke_model.assert_called_once_with(
            modelId="mistral.mistral-large-2402-v1:0",
            contentType="application/json",
            accept="application/json",
            body=json.dumps(
                {
                    "prompt": "Voici un texte à résumer : Ceci est un exemple de texte.",
                    "max_tokens": 8192,
                    "temperature": 0.7,
                    "top_p": 0.1,
                    "top_k": 50,
                }
            ),
        )

        # Vérifier le résultat
        self.assertEqual(result, "Résumé du texte")


if __name__ == "__main__":
    unittest.main()
