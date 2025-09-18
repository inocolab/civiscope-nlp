import unittest

from common.libs.schemas.get_presigned_url_response import GetPresignedUrl, PreSignedS3


class TestGetPresignedUrlResponse(unittest.TestCase):

    def test_pre_signed_s3(self):
        data = {"url": "https://example.com", "fields": {"key": "value"}}
        pre_signed_s3 = PreSignedS3(**data)
        self.assertEqual(pre_signed_s3.url, "https://example.com")
        self.assertEqual(pre_signed_s3.fields, {"key": "value"})

    def test_get_presigned_url(self):
        data = {
            "preSignedUrl": {"url": "https://example.com", "fields": {"key": "value"}},
            "fileName": "example.txt",
        }
        get_presigned_url = GetPresignedUrl(**data)
        self.assertEqual(get_presigned_url.preSignedUrl.url, "https://example.com")
        self.assertEqual(get_presigned_url.preSignedUrl.fields, {"key": "value"})
        self.assertEqual(get_presigned_url.fileName, "example.txt")
