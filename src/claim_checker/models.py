from typing import Literal

from pydantic import BaseModel, Field

Label = Literal["Supported", "Mixed", "Insufficient", "Contradicted"]
Confidence = Literal["low", "moderate", "high"]
Strictness = Literal["lenient", "standard", "strict"]


class Settings(BaseModel):
    context: str = Field("", max_length=300)
    since_year: int | None = Field(None, ge=1950, le=2026)
    humans_only: bool = False
    strictness: Strictness = "standard"
    max_rewrites: int = Field(2, ge=0, le=3)
    guardrail: bool = True


class Record(BaseModel):
    pmid: str
    title: str
    year: str = ""
    abstract: str = ""
    pub_types: list[str] = Field(default_factory=list)


class Draft(BaseModel):
    """The Analyst's model-written part of the verdict."""

    label: Label
    confidence: Confidence
    summary: str
    citations: list[str] = Field(description="PMIDs from the retrieved records that support the summary")


class Verdict(Draft):
    study_counts: dict[str, int] = Field(default_factory=dict)
    skeptic_notes: list[str] = Field(default_factory=list)
    cached: bool = False
    settings: Settings = Field(default_factory=Settings)
    blocked: bool = False
