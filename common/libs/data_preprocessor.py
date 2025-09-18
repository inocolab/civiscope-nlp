import re
from csv import DictReader, DictWriter
from io import StringIO
from typing import List
import html

from aws_lambda_powertools import Logger

logger = Logger()


class DataPreprocessor:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.dict_reader = None

    def preprocess(self) -> DictReader:
        logger.debug("Starting preproccess")

        content = self._read_file_with_encoding()
        cleaned_content = self._clean_special_characters_html(content)

        string_buffer = StringIO(cleaned_content)

        self.dict_reader = DictReader(
            string_buffer, delimiter=",", quotechar='"', skipinitialspace=True
        )

        return self.dict_reader

    def _read_file_with_encoding(self) -> str:
        encodings = ["utf-8", "cp1252", "iso-8859-1", "latin1"]

        for encoding in encodings:
            try:
                with open(self.file_path, "r", encoding=encoding) as f:
                    content = f.read()
                logger.debug(f"File successfully read with encoding: {encoding}")
                return content
            except UnicodeDecodeError:
                logger.debug(f"Failed to read with encoding: {encoding}")
                continue

        raise ValueError(
            f"Could not decode file {self.file_path} with any supported encoding"
        )

    def read_file(self) -> DictReader:
        logger.debug(f"reading file : {self.file_path}")
        self.dict_reader = DictReader(open(self.file_path, "r", encoding="utf-8"))
        return self.dict_reader

    def extract_title_and_text(self, join=None) -> str | List[str]:
        logger.debug(f"extracting title and text : {self.file_path}")
        if join is not None:
            return f"{join}".join(
                [
                    row["Titre"].strip().replace(".", "") + ". " + row["Texte"].lstrip()
                    for row in self.dict_reader
                ]
            )
        return [
            row["Titre"].strip().replace(".", "") + ". " + row["Texte"].lstrip()
            for row in self.dict_reader
        ]

    def write_processed_data(self, data: DictReader, output_file_path=None):
        if not data:
            return
        if output_file_path is None:
            output_file_path = self.file_path

        with open(output_file_path, "w", newline="") as csvfile:
            fieldnames = data.fieldnames
            writer = DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for row in data:
                writer.writerow(row)

    @staticmethod
    def _clean_special_characters_html(content: str) -> str:

        return (
            html.unescape(content)
            .replace("&#8217;", "'")
            .replace("&#8230;", "…")
            .replace("\uFFFD", "")  # caractère inconnu
        )

    @staticmethod
    def _clean_misplaced_commas(csv_lines):
        csv_lines_to_return = [csv_lines[0].replace('"objet,"', '""objet"","')]
        csv_lines_to_return.extend(
            [
                csv_line.replace('"article,"', '""article"","').replace(
                    '"",publie"""', '""publie"""'
                )
                for csv_line in csv_lines[1:]
            ]
        )
        return csv_lines_to_return

    @staticmethod
    def _remove_last_header(csv_lines):
        return [csv_line[0 : csv_line.rfind(",")] for csv_line in csv_lines]

    @staticmethod
    def _clean_double_quotes_inside_fields(csv_lines):
        return [
            re.sub('(?<!")"(?!")', "", csv_line).replace('""', '"')
            for csv_line in csv_lines
        ]
