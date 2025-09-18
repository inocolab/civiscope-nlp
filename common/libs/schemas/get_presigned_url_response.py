from pydantic import BaseModel


class PreSignedS3(BaseModel):
    url: str
    fields: object


class GetPresignedUrl(BaseModel):
    preSignedUrl: PreSignedS3
    fileName: str
