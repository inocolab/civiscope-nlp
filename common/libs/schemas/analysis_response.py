from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class AnalysisType(str, Enum):
    QUALITATIVE = "qualitative"
    QUANTITATIVE = "quantitative"
    ANOMALY = "anomaly"


class QuantitativeAnalysisResponse(BaseModel):
    positive_comments_total: int = 0
    negative_comments_total: int = 0
    rejected_comments_indexes: List[str] = Field(default_factory=list)
