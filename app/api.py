from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from .config import settings
from .history import append_history, get_history
from .llm import LLMError, analyze_competitor_image, analyze_competitor_text, analyze_page_multimodal
from .parse_demo import parse_demo_url
from .schemas import (
    AnalyzeImageResponse,
    AnalyzeTextRequest,
    AnalyzeTextResponse,
    HistoryResponse,
    ParseDemoRequest,
    ParseDemoResponse,
    TextAnalysis,
)


router = APIRouter()


@router.post("/analyze_text", response_model=AnalyzeTextResponse)
def analyze_text(payload: AnalyzeTextRequest) -> AnalyzeTextResponse:
    try:
        model, data = analyze_competitor_text(text=payload.text)
        analysis = TextAnalysis(**data)
        response = AnalyzeTextResponse(model=model, analysis=analysis)
        append_history(
            path=settings.history_path,
            endpoint="/analyze_text",
            input_payload={"text_preview": payload.text[:300]},
            result_payload=analysis.model_dump(),
        )
        return response
    except LLMError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Unexpected error") from e


@router.post("/analyze_image", response_model=AnalyzeImageResponse)
async def analyze_image(
    file: UploadFile = File(...),
    context: str | None = Form(default=None),
) -> AnalyzeImageResponse:
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Empty file")
        mime = file.content_type or "image/png"

        model, data = analyze_competitor_image(image_bytes=content, mime=mime, user_context=context)
        response = AnalyzeImageResponse(
            model=model,
            description=str(data.get("description", "")),
            marketing_insights=list(data.get("marketing_insights", []) or []),
            visual_style_score=int(data.get("visual_style_score", 0)),
            visual_style_notes=list(data.get("visual_style_notes", []) or []),
        )

        append_history(
            path=settings.history_path,
            endpoint="/analyze_image",
            input_payload={"filename": file.filename, "mime": mime, "context_preview": (context or "")[:200]},
            result_payload=response.model_dump(exclude={"ok"}),
        )
        return response
    except HTTPException:
        raise
    except LLMError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Unexpected error") from e


@router.post("/parse_demo", response_model=ParseDemoResponse)
def parse_demo(payload: ParseDemoRequest) -> ParseDemoResponse:
    try:
        parsed = parse_demo_url(url=str(payload.url))
        model, insights = analyze_page_multimodal(
            url=parsed.url,
            extracted_text=parsed.extracted_text,
            screenshot_bytes=parsed.screenshot_bytes,
            screenshot_mime="image/png" if parsed.screenshot_bytes else None,
        )

        response = ParseDemoResponse(
            model=model,
            url=parsed.url,
            screenshot_saved=bool(parsed.screenshot_path),
            page_title=parsed.title,
            extracted_text_preview=(parsed.extracted_text[:500] + ("…" if len(parsed.extracted_text) > 500 else "")),
            insights=insights,
        )
        append_history(
            path=settings.history_path,
            endpoint="/parse_demo",
            input_payload={"url": str(payload.url)},
            result_payload={"page_title": parsed.title, "insights_keys": list(insights.keys())[:30]},
        )
        return response
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except LLMError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Unexpected error") from e


@router.get("/history", response_model=HistoryResponse)
def history() -> HistoryResponse:
    items = get_history(path=settings.history_path, limit=10)
    return HistoryResponse(items=items)

