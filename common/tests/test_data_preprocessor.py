import unittest
from csv import DictReader
from io import StringIO
from unittest.mock import mock_open, patch

from common.libs.data_preprocessor import DataPreprocessor


class TestDataPreprocessor(unittest.TestCase):
    def setUp(self):
        self.file_path = "data_csv/data.csv"
        self.csv_content = "Titre,Texte\n" + "Title1,Text1\n" + "Title2,Text2\n"
        self.preprocessor = DataPreprocessor(self.file_path)

    @patch(
        "builtins.open",
        new_callable=mock_open,
        read_data='"objet,""id_objet"",""id_forum"",""Date"",""Heure"",""Titre"",""Texte"",""Auteur"",""Email"",""Statut""";;;;;;;;;;;;;;;;;;;;;;;;;\n"article,""2967"",""1021078"",""05/02/2024"",""21:59"",""Mal r�dig� et incomplet"",""Il est consternant de constater qu&#8217";il n&#8217;est pr�vu aucune mesure destin�e � conna�tre l&#8217;"�tat sanitaire des populations qui vont se disperser."","""","""",""publie""";;;;;;;;;;;;;;;;;;;;;;',
    )
    def test_preprocess(self, mock_file):
        result = self.preprocessor.preprocess()
        self.assertIsInstance(result, DictReader)
        self.assertEqual(
            list(result),
            [
                {
                    "Auteur": "",
                    "Date": "05/02/2024",
                    "Email": "",
                    "Heure": "21:59",
                    "Texte": "Il est consternant de constater qu'il n'est pr�vu aucune mesure "
                    "destin�e � conna�tre l'�tat sanitaire des populations qui vont se "
                    "disperser.",
                    "Titre": "Mal r�dig� et incomplet",
                    "id_forum": "1021078",
                    "id_objet": "2967",
                    "objet": "article",
                }
            ],
        )

    @patch(
        "builtins.open",
        new_callable=mock_open,
        read_data="Titre,Texte\nTitle1,Text1\nTitle2,Text2\n",
    )
    def test_read_file(self, mock_file):
        result = self.preprocessor.read_file()
        self.assertIsInstance(result, DictReader)
        self.assertEqual(
            list(result),
            [
                {"Titre": "Title1", "Texte": "Text1"},
                {"Titre": "Title2", "Texte": "Text2"},
            ],
        )

    @patch(
        "builtins.open",
        new_callable=mock_open,
        read_data='"objet,""id_objet"",""id_forum"",""Date"",""Heure"",""Titre"",""Texte"",""Auteur"",""Email"",""Statut""";;;;;;;;;;;;;;;;;;;;;;;;;\n"article,""2967"",""1021078"",""05/02/2024"",""21:59"",""Mal r�dig� et incomplet"",""Il est consternant de constater qu&#8217";il n&#8217;est pr�vu aucune mesure destin�e � conna�tre l&#8217;"�tat sanitaire des populations qui vont se disperser."","""","""",""publie""";;;;;;;;;;;;;;;;;;;;;;',
    )
    def test_extract_title_and_text(self, mock_file):
        self.preprocessor.preprocess()
        result = self.preprocessor.extract_title_and_text()
        self.assertEqual(
            result,
            [
                "Mal r�dig� et incomplet. Il est consternant de constater qu'il n'est pr�vu aucune mesure destin�e � conna�tre l'�tat sanitaire des populations qui vont se disperser."
            ],
        )

    @patch("builtins.open", new_callable=mock_open)
    def test_write_processed_data(self, mock_file):
        data = DictReader(StringIO(self.csv_content))
        self.preprocessor.write_processed_data(data, "output.csv")
        mock_file.assert_called_with("output.csv", "w", newline="")
        handle = mock_file()
        handle.write.assert_called()
