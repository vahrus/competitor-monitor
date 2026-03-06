from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from typing import Any


_lock = threading.Lock()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_read_json(path: str) -> list[dict[str, Any]]:
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        return []
    except Exception:
        return []


def _atomic_write_json(path: str, data: Any) -> None:
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def append_history(
    *,
    path: str,
    endpoint: str,
    input_payload: dict[str, Any] | None,
    result_payload: dict[str, Any] | None,
    keep_last: int = 10,
) -> dict[str, Any]:
    entry = {
        "ts": _now_iso(),
        "endpoint": endpoint,
        "input": input_payload or {},
        "result": result_payload or {},
    }

    with _lock:
        items = _safe_read_json(path)
        items.append(entry)
        items = items[-keep_last:]
        _atomic_write_json(path, items)
    return entry


def get_history(*, path: str, limit: int = 10) -> list[dict[str, Any]]:
    with _lock:
        items = _safe_read_json(path)
    return items[-limit:]
