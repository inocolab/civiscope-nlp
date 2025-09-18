from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class PreSignedS3(BaseModel):
    url: str
    fields: object


class StateProcess(str, Enum):
    process = "PROCESS"
    finish = "FINISH"


class Parts(BaseModel):
    title: str
    content: str


class Results(BaseModel):
    title: str
    contents: List[Parts] = Field(default_factory=list)


class GetResults(BaseModel):
    fileName: str
    date: int
    originFileName: str
    results: List[Results] = Field(default_factory=list)
    state: StateProcess
