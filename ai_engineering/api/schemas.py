"""Public HTTP contracts."""
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, StrictBool


class Dataset(BaseModel):
    id: UUID
    filename: str
    size_bytes: int
    row_count: int
    column_count: int
    created_at: datetime


class DatasetPage(BaseModel):
    items: list[Dataset]
    limit: int
    offset: int
    total: int


class Health(BaseModel):
    status: Literal["ok"]


class Error(BaseModel):
    detail: str


class ColumnProfile(BaseModel):
    type: str
    missing: int
    unique: int
    min: int | float | None = None
    max: int | float | None = None


class LabelProfile(BaseModel):
    count: int
    fraction: float


class TargetProfile(BaseModel):
    name: str
    missing: int
    classes: dict[str, LabelProfile]


class Profile(BaseModel):
    row_count: int
    column_count: int
    duplicate_rows: int
    columns: dict[str, ColumnProfile]
    target: TargetProfile | None = None


class ColumnRule(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    type: Literal["string", "integer", "number", "boolean"]
    required: StrictBool = False
    unique: StrictBool = False
    min: int | FiniteFloat | None = None
    max: int | FiniteFloat | None = None
    allowed: list[str | StrictBool | int | FiniteFloat] | None = None


class ValidationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    columns: Annotated[dict[str, ColumnRule], Field(min_length=1)]
    allow_extra: StrictBool = False


class Issue(BaseModel):
    row: int | None
    column: str
    code: str


class ValidationReport(BaseModel):
    valid: bool
    row_count: int
    errors: list[Issue]


Metric = Literal["cosine", "euclidean"]


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: Annotated[list[FiniteFloat], Field(min_length=1, max_length=1024)]
    k: Annotated[int, Field(strict=True, ge=1, le=100)] = 5
    metric: Metric = "cosine"


class Match(BaseModel):
    id: str
    score: float


class SearchReport(BaseModel):
    metric: Metric
    features: list[str]
    candidate_count: int
    results: list[Match]
