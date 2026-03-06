from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options

from .config import settings


def _now_slug() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def _clean_text(s: str) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s


@dataclass(frozen=True)
class ParsedPage:
    url: str
    title: str | None
    extracted_text: str
    screenshot_bytes: bytes | None
    screenshot_path: str | None


def _build_driver() -> webdriver.Chrome:
    opts = Options()
    if settings.selenium_headless:
        # new headless mode is more stable on recent Chrome
        opts.add_argument("--headless=new")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1440,900")
    opts.add_argument("--lang=ru-RU")
    return webdriver.Chrome(options=opts)


def parse_demo_url(*, url: str) -> ParsedPage:
    """
    Opens URL in Chrome (Selenium), captures screenshot and extracts readable text.
    """
    driver = None
    try:
        driver = _build_driver()
        driver.set_page_load_timeout(settings.selenium_pageload_timeout_seconds)
        driver.get(url)

        # Screenshot
        screenshot_bytes = None
        screenshot_path = None
        try:
            screenshot_bytes = driver.get_screenshot_as_png()
            artifacts_dir = Path("artifacts") / "screenshots"
            artifacts_dir.mkdir(parents=True, exist_ok=True)
            screenshot_path = str(artifacts_dir / f"parse_demo-{_now_slug()}.png")
            with open(screenshot_path, "wb") as f:
                f.write(screenshot_bytes)
        except Exception:
            screenshot_bytes = None
            screenshot_path = None

        html = driver.page_source or ""
        title = None
        try:
            title = driver.title
        except Exception:
            title = None

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)
        text = _clean_text(text)
        if len(text) > 25_000:
            text = text[:25_000] + "…"

        return ParsedPage(
            url=url,
            title=title,
            extracted_text=text,
            screenshot_bytes=screenshot_bytes,
            screenshot_path=screenshot_path,
        )
    except WebDriverException as e:
        raise RuntimeError(
            "Selenium/Chrome failed to start or open URL. "
            "Ensure Google Chrome is installed and Selenium can manage ChromeDriver."
        ) from e
    finally:
        try:
            if driver is not None:
                driver.quit()
        except Exception:
            pass

