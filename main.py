from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import router as api_router
from app.config import HealthResponse, settings


def create_app() -> FastAPI:
    app = FastAPI(title="Competitor Monitor (Multimodal MVP)", version="1.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(ok=True, text_model=settings.openai_text_model, vision_model=settings.openai_vision_model)

    app.include_router(api_router)

    # Mini web UI
    app.mount("/", StaticFiles(directory="static", html=True), name="static")

    return app


app = create_app()

