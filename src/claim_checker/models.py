from typing import Literal

from pydantic import BaseModel, Field

Label = Literal["Supported", "Mixed", "Insufficient", "Contradicted"]
Confidence = Literal["low", "moderate", "high"]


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
