from __future__ import annotations

from pydantic import BaseModel, Field, HttpUrl


class AnalyzeTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)


class TextAnalysis(BaseModel):
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    unique_offers: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class AnalyzeTextResponse(BaseModel):
    ok: bool = True
    model: str
    analysis: TextAnalysis


class AnalyzeImageResponse(BaseModel):
    ok: bool = True
    model: str
    description: str
    marketing_insights: list[str] = Field(default_factory=list)
    visual_style_score: int = Field(ge=0, le=10)
    visual_style_notes: list[str] = Field(default_factory=list)


class ParseDemoRequest(BaseModel):
    url: HttpUrl


class ParseDemoResponse(BaseModel):
    ok: bool = True
    model: str
    url: str
    screenshot_saved: bool
    page_title: str | None = None
    extracted_text_preview: str
    insights: dict


class HistoryResponse(BaseModel):
    ok: bool = True
    items: list[dict]
