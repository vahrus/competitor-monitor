from __future__ import annotations

import base64
import json
import re
from typing import Any

from openai import OpenAI

from .config import settings


class LLMError(RuntimeError):
    pass


def _extract_json(text: str) -> dict[str, Any]:
    text = (text or "").strip()
    if not text:
        raise LLMError("Empty model output")
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    # Fallback: try to find a JSON object in the text.
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    raise LLMError("Failed to parse JSON from model output")


def _client() -> OpenAI:
    if not settings.openai_api_key:
        raise LLMError("OPENAI_API_KEY is not set")
    return OpenAI(api_key=settings.openai_api_key)


def analyze_competitor_text(*, text: str) -> tuple[str, dict[str, Any]]:
    client = _client()
    model = settings.openai_text_model

    system = (
     """Ты — эксперт по конкурентному анализу. Проанализируй предоставленный текст конкурента и верни структурированный JSON-ответ. Формат ответа строго JSON: 
Формат ответа (строго JSON) :
{ "strengths": ["сильная сторона 1", "сильная сторона 2", ... ],
"weaknesses": ["слабая сторона 1", "слабая сторона 2", ... ],
"unique_offers": ["уникальное предложение 1", "уникальное предложение 2", ... ],
"recommendations": ["рекомендация 1", "рекомендация 2", ... ],
"summary": "Краткое резюме анализа"}
Важно:
Каждый массив должен содержать 3-5 пунктов
Пиши на русском языке
Будь конкретен и практичен в рекомендациях"""
    )
  #  system = (
  #      "Ты — ассистент по мониторингу конкурентов. "
  #      "Верни ТОЛЬКО валидный JSON-объект без markdown. "
  #      "Схема: {strengths: string[], weaknesses: string[], unique_offers: string[], recommendations: string[]}."
  #  )
    user = (
        "Проанализируй конкурентный текст и верни структурированную аналитику.\n\n"
        f"Текст конкурента:\n{text}"
    )

    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
    )

    content = (resp.choices[0].message.content or "").strip()
    data = _extract_json(content)

    for k in ["strengths", "weaknesses", "unique_offers", "recommendations"]:
        if k not in data or not isinstance(data.get(k), list):
            data[k] = []
    return model, data


def _b64_data_url(image_bytes: bytes, mime: str) -> str:
    b64 = base64.b64encode(image_bytes).decode("ascii")
    return f"data:{mime};base64,{b64}"


def analyze_competitor_image(
    *,
    image_bytes: bytes,
    mime: str,
    user_context: str | None = None,
) -> tuple[str, dict[str, Any]]:
    client = _client()
    model = settings.openai_vision_model

    system = (
        "Ты — ассистент по мониторингу конкурентов и визуальному анализу. "
        "Верни ТОЛЬКО валидный JSON-объект без markdown. "
        "Схема: {description: string, marketing_insights: string[], visual_style_score: number (0-10), visual_style_notes: string[]}."
    )
#    system = (
#        "Ты — ассистент по мониторингу конкурентов и визуальному анализу. "
#        "Верни ТОЛЬКО валидный JSON-объект без markdown. "
#        "Схема: {description: string, marketing_insights: string[], visual_style_score: number (0-10), visual_style_notes: string[]}."
#    )
    prompt = (
        "Проанализируй изображение (баннер/сайт/упаковка конкурента).\n"
        "Нужно: описание, маркетинговые инсайты, оценка визуального стиля (0-10) и пояснения.\n"
    )
    if user_context:
        prompt += f"\nКонтекст пользователя:\n{user_context}\n"

    img_url = _b64_data_url(image_bytes, mime)

    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": img_url}},
                ],
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )

    content = (resp.choices[0].message.content or "").strip()
    data = _extract_json(content)

    if not isinstance(data.get("description"), str):
        data["description"] = ""
    if not isinstance(data.get("marketing_insights"), list):
        data["marketing_insights"] = []
    if not isinstance(data.get("visual_style_notes"), list):
        data["visual_style_notes"] = []

    score = data.get("visual_style_score", 0)
    try:
        score_int = int(round(float(score)))
    except Exception:
        score_int = 0
    data["visual_style_score"] = max(0, min(10, score_int))

    return model, data


def analyze_page_multimodal(
    *,
    url: str,
    extracted_text: str,
    screenshot_bytes: bytes | None,
    screenshot_mime: str | None,
) -> tuple[str, dict[str, Any]]:
    """
    Returns insights JSON object. This endpoint is intentionally flexible:
    we don't enforce a rigid schema, but we enforce JSON object output.
    """
    client = _client()
    model = settings.openai_vision_model

    system = (
        "Ты — ассистент по мониторингу конкурентов. "
        "Верни ТОЛЬКО валидный JSON-объект без markdown. "
        "Сфокусируйся на позиционировании, УТП, тоне, визуальном стиле, CTA, офферах."
    )

    user_text = (
        f"Проанализируй страницу конкурента по URL: {url}\n\n"
        "Вот извлечённый текст со страницы (может быть неполным):\n"
        f"{extracted_text}\n\n"
        "Верни JSON с ключами по смыслу (например: summary, offers, usp, tone, audience, cta, weaknesses, recommendations)."
    )

    content: list[dict[str, Any]] = [{"type": "text", "text": user_text}]
    if screenshot_bytes and screenshot_mime:
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": _b64_data_url(screenshot_bytes, screenshot_mime)},
            }
        )

    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": content},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
    )

    raw = (resp.choices[0].message.content or "").strip()
    data = _extract_json(raw)
    return model, data

