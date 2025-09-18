import unittest

from common.libs.schemas.analysis_response import QuantitativeAnalysisResponse


class TestQuantitativeAnalysisResponse(unittest.TestCase):

    def test_default_values(self):
        response = QuantitativeAnalysisResponse()
        self.assertEqual(response.positive_comments_total, 0)
        self.assertEqual(response.negative_comments_total, 0)
        self.assertEqual(response.rejected_comments_indexes, [])

    def test_custom_values(self):
        response = QuantitativeAnalysisResponse(
            positive_comments_total=5,
            negative_comments_total=3,
            rejected_comments_indexes=["1", "2"],
        )
        self.assertEqual(response.positive_comments_total, 5)
        self.assertEqual(response.negative_comments_total, 3)
        self.assertEqual(response.rejected_comments_indexes, ["1", "2"])
