"""Public prediction contracts used by FastAPI and the offline OpenAPI reference."""

from typing import Literal
from pydantic import BaseModel


class Contribution(BaseModel):
    feature: str
    value: float
    shap: float


class Explanation(BaseModel):
    base: float
    output: float
    contributions: list[Contribution]


class ScoredRow(BaseModel):
    id: int
    transaction_id: str
    amount: float
    predicted: Literal[0, 1]
    actual: Literal[0, 1] | None = None
    score: float
    risk: Literal["Low", "Medium", "High", "Critical"]
    version: str
    duration_ms: float
    created: str
    batch_id: int | None = None
    threshold: float


class SingleResult(ScoredRow):
    explanation: Explanation


class Evaluation(BaseModel):
    tn: int
    fp: int
    fn: int
    tp: int
    correct: int
    incorrect: int


class BatchResult(BaseModel):
    batch_id: int
    total: int
    flagged: int
    legitimate: int
    flagged_value: float
    duration_s: float
    distribution: dict[str, int]
    preview: list[ScoredRow]
    evaluation: Evaluation | None = None
