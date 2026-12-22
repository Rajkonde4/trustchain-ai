from typing import Any
from pydantic import BaseModel, Field


class ReportSummaryResponse(BaseModel):
    id: str = Field(alias="_id")
    filename: str
    verification_status: str | None = None
    document_category: str | None = None
    fraud_risk: str | None = None
    confidence_score: float | int | None = None
    document_hash: str | None = None
    verification_token: str | None = None
    created_at: Any | None = None

    model_config = {"populate_by_name": True}


class ReportDetailResponse(ReportSummaryResponse):
    extracted_fields: dict[str, str | None] = Field(default_factory=dict)
    quality_issues: list[Any] = Field(default_factory=list)
    reasons: list[Any] = Field(default_factory=list)
    has_extracted_text: bool = False


class PublicVerifyResponse(BaseModel):
    verification_status: str | None = None
    document_category: str | None = None
    fraud_risk: str | None = None
    document_hash: str | None = None