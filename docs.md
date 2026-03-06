# Документация: Competitor Monitor (Multimodal MVP)

## Структура проекта
```
competitor-monitor/
  app/
    api.py            # API роуты FastAPI
    config.py         # настройки (env) + health schema
    history.py        # история запросов (history.json)
    llm.py            # OpenAI: text + vision + JSON output
    parse_demo.py     # Selenium: открыть URL, скриншот, извлечь текст
    schemas.py        # Pydantic схемы
  static/
    index.html        # мини-UI
    app.js
    styles.css
  artifacts/
    screenshots/      # скриншоты /parse_demo (создаётся автоматически)
  main.py             # создание FastAPI + статический UI
  requirements.txt
  history.json
  .env.example
  README.md
  docs.md
```

## Конфигурация (env)
Файл `.env` (см. `.env.example`):
- **`OPENAI_API_KEY`**: ключ OpenAI
- **`OPENAI_TEXT_MODEL`**: по умолчанию `gpt-4.1`
- **`OPENAI_VISION_MODEL`**: по умолчанию `gpt-4o-mini`
- **`HISTORY_PATH`**: по умолчанию `history.json`
- **`SELENIUM_HEADLESS`**: `1/0` (по умолчанию headless)
- **`SELENIUM_PAGELOAD_TIMEOUT_SECONDS`**: таймаут загрузки страницы

## API
Все ответы возвращаются в **JSON**.

### `GET /health`
Проверка сервиса.

Ответ:
```json
{"ok": true, "text_model": "gpt-4.1", "vision_model": "gpt-4o-mini"}
```

### `POST /analyze_text`
Анализ конкурентного текста.

Тело запроса:
```json
{"text": "..." }
```

Ответ (пример):
```json
{
  "ok": true,
  "model": "gpt-4.1",
  "analysis": {
    "strengths": ["..."],
    "weaknesses": ["..."],
    "unique_offers": ["..."],
    "recommendations": ["..."]
  }
}
```

Пример cURL:
```bash
curl -s http://127.0.0.1:8000/analyze_text \
  -H "Content-Type: application/json" \
  -d '{"text":"Текст конкурента..."}' | jq
```

### `POST /analyze_image`
Анализ изображения конкурента (banner/site/packaging).

Формат: `multipart/form-data`
- `file`: изображение
- `context` (опционально): строка

Ответ (пример):
```json
{
  "ok": true,
  "model": "gpt-4o-mini",
  "description": "…",
  "marketing_insights": ["…"],
  "visual_style_score": 8,
  "visual_style_notes": ["…"]
}
```

Пример cURL:
```bash
curl -s http://127.0.0.1:8000/analyze_image \
  -F "file=@./banner.png" \
  -F "context=Это баннер конкурента" | jq
```

### `POST /parse_demo`
Демо-сбор данных: открыть страницу через Selenium+Chrome, сделать скриншот, извлечь текст и отправить на анализ.

Тело запроса:
```json
{"url":"https://example.com"}
```

Ответ (пример):
```json
{
  "ok": true,
  "model": "gpt-4o-mini",
  "url": "https://example.com",
  "screenshot_saved": true,
  "page_title": "Example Domain",
  "extracted_text_preview": "…",
  "insights": { "summary": "...", "usp": ["..."], "recommendations": ["..."] }
}
```

Пример cURL:
```bash
curl -s http://127.0.0.1:8000/parse_demo \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}' | jq
```

### `GET /history`
Возвращает последние 10 запросов.

Ответ:
```json
{
  "ok": true,
  "items": [
    {"ts":"...","endpoint":"/analyze_text","input":{...},"result":{...}}
  ]
}
```

## Мультимодальные функции
- **Текст**: строгий JSON-ответ с 4 списками (strengths/weaknesses/unique_offers/recommendations).
- **Изображения**: vision-анализ с описанием, маркетинговыми инсайтами, оценкой визуального стиля (0–10) и заметками.
- **URL demo**: Selenium даёт скриншот + извлечённый текст, затем модель выдаёт JSON-инсайты по позиционированию/офферам/CTA и рекомендациям.

