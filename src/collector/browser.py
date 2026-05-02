from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from playwright.async_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    async_playwright,
)

LOCALE = "ko-KR"
TIMEZONE = "Asia/Seoul"
VIEWPORT_WIDTH = 1280
VIEWPORT_HEIGHT = 800


class BrowserSession:
    """Manages a Playwright browser context configured for Korean locale."""

    def __init__(
        self,
        headless: bool = False,
        log_network: bool = False,
    ) -> None:
        self._headless = headless
        self._log_network = log_network
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    async def start(self) -> Page:
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self._headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--lang=ko-KR",
            ],
        )
        self._context = await self._browser.new_context(
            locale=LOCALE,
            timezone_id=TIMEZONE,
            viewport={"width": VIEWPORT_WIDTH, "height": VIEWPORT_HEIGHT},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        )

        if self._log_network:
            self._context.on("request", self._on_request)
            self._context.on("response", self._on_response)

        self._page = await self._context.new_page()
        return self._page

    async def stop(self) -> None:
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    @property
    def page(self) -> Page:
        if self._page is None:
            raise RuntimeError("BrowserSession not started. Call start() first.")
        return self._page

    def _on_request(self, request: object) -> None:
        pass  # extend for network logging when needed

    def _on_response(self, response: object) -> None:
        pass

    async def __aenter__(self) -> Page:
        return await self.start()

    async def __aexit__(self, *_: object) -> None:
        await self.stop()


@asynccontextmanager
async def open_browser(
    url: str,
    headless: bool = False,
    log_network: bool = False,
) -> AsyncGenerator[tuple[BrowserSession, Page], None]:
    """Convenience context manager that opens a browser and navigates to url."""
    session = BrowserSession(headless=headless, log_network=log_network)
    page = await session.start()
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        yield session, page
    finally:
        await session.stop()
