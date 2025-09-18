import os
import unittest
from unittest.mock import patch, MagicMock
from common.libs.analysis.mistral import MistralAnalysis


class TestMistralAnalysis(unittest.TestCase):
    """
    Teste la classe MistralAnalysis.
    """

    def setUp(self):
        self.prompt = "Analyse ce texte : {texte}"

        # Mock des variables d'environnement (clé API)
        patch.dict(os.environ, {"MISTRAL_API_KEY": "fake_api_key"}).start()

        self.instance = MistralAnalysis(self.prompt)

    def test_singleton(self):
        # WHEN
        instance1 = MistralAnalysis("Prompt 1")
        instance2 = MistralAnalysis("Prompt 2")

        # THEN
        self.assertIs(instance1, instance2)

    @patch("mistralai.Chat.complete")
    def test_analyze_success(self, mock_chat):
        # GIVEN
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content="Réponse simulée"))
        ]
        mock_chat.return_value = mock_response
        message = {"texte": "La révolution industrielle"}

        # WHEN
        result = self.instance.analyse(**message)

        # THEN
        self.assertEqual(result, "Réponse simulée")

    @patch("mistralai.Chat.complete")
    def test_analyze_api_error(self, mock_chat):
        # GIVEN
        mock_chat.side_effect = Exception("Erreur réseau")
        message = {"texte": "Les + fort INOCO"}

        # WHEN & THEN
        with self.assertRaises(Exception) as context:
            self.instance.analyse(**message)

        self.assertEqual(str(context.exception), "Erreur réseau")
