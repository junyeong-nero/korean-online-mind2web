from __future__ import annotations

import io
from pathlib import Path

from PIL import Image
from playwright.async_api import Page

TARGET_WIDTH = 1280
TARGET_HEIGHT = 800


async def capture(
    page: Page,
    step: int,
    task_id: str,
    output_dir: Path,
) -> str:
    """Take a full-page screenshot, resize to 1280x800, save as PNG.

    Returns the filename (not the full path) so callers can store it in the trace.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{task_id}_step_{step:03d}.png"
    filepath = output_dir / filename

    raw_bytes = await page.screenshot(full_page=False)

    img = Image.open(io.BytesIO(raw_bytes))
    if img.size != (TARGET_WIDTH, TARGET_HEIGHT):
        img = img.resize((TARGET_WIDTH, TARGET_HEIGHT), Image.LANCZOS)

    img.save(filepath, format="PNG", optimize=True)
    return filename
