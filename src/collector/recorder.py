from __future__ import annotations

import asyncio
import time
from pathlib import Path
from typing import Callable

from playwright.async_api import Page

from src.collector.screenshot import capture
from src.schemas.task import Action, ActionType

# JS injected into every page to forward DOM events back to Python via
# the exposed __recordAction__ function.
_INJECT_JS = """
(function () {
    if (window.__mind2web_injected__) return;
    window.__mind2web_injected__ = true;

    function getSelector(el) {
        if (!el || el === document.body) return 'body';
        if (el.id) return '#' + el.id;
        if (el.name) return '[name="' + el.name + '"]';
        const parts = [];
        while (el && el.nodeType === Node.ELEMENT_NODE) {
            let idx = 0;
            let sib = el.previousSibling;
            while (sib) { if (sib.nodeType === Node.ELEMENT_NODE && sib.nodeName === el.nodeName) idx++; sib = sib.previousSibling; }
            const tag = el.nodeName.toLowerCase();
            const part = idx ? tag + ':nth-of-type(' + (idx + 1) + ')' : tag;
            parts.unshift(part);
            el = el.parentNode;
        }
        return parts.join(' > ');
    }

    function getLabel(el) {
        if (!el) return '알 수 없는 요소';
        return (
            el.getAttribute('aria-label') ||
            el.getAttribute('placeholder') ||
            el.getAttribute('title') ||
            el.getAttribute('alt') ||
            el.innerText?.trim().slice(0, 60) ||
            el.getAttribute('name') ||
            el.tagName.toLowerCase()
        );
    }

    document.addEventListener('click', function (e) {
        const el = e.target;
        window.__recordAction__({
            action_type: 'click',
            element: getLabel(el),
            selector: getSelector(el),
            x: Math.round(e.clientX),
            y: Math.round(e.clientY),
            value: null,
        });
    }, true);

    document.addEventListener('change', function (e) {
        const el = e.target;
        if (el.tagName === 'SELECT') {
            window.__recordAction__({
                action_type: 'select',
                element: getLabel(el),
                selector: getSelector(el),
                value: el.options[el.selectedIndex]?.text || el.value,
                x: null, y: null,
            });
        }
    }, true);

    document.addEventListener('input', function (e) {
        const el = e.target;
        if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
            window.__recordAction__({
                action_type: 'type',
                element: getLabel(el),
                selector: getSelector(el),
                value: el.value,
                x: null, y: null,
            });
        }
    }, true);

    document.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') {
            const el = e.target;
            window.__recordAction__({
                action_type: 'type',
                element: getLabel(el),
                selector: getSelector(el),
                value: '[ENTER]',
                x: null, y: null,
            });
        }
    }, true);

    let lastScrollTime = 0;
    document.addEventListener('scroll', function (e) {
        const now = Date.now();
        if (now - lastScrollTime < 500) return;
        lastScrollTime = now;
        window.__recordAction__({
            action_type: 'scroll',
            element: '페이지',
            selector: null,
            value: null,
            x: Math.round(window.scrollX),
            y: Math.round(window.scrollY),
        });
    }, true);

    document.addEventListener('mouseover', function (e) {
        const el = e.target;
        const tag = el.tagName?.toLowerCase();
        if (['a', 'button', 'li', 'img'].includes(tag)) {
            window.__recordAction__({
                action_type: 'hover',
                element: getLabel(el),
                selector: getSelector(el),
                value: null,
                x: Math.round(e.clientX),
                y: Math.round(e.clientY),
            });
        }
    }, true);
})();
"""

# Debounce window for type events to avoid flooding one keystroke per character
_TYPE_DEBOUNCE_SECONDS = 1.0
# Hover events are very noisy; only record if the element differs from last
_HOVER_COOLDOWN_SECONDS = 2.0


class ActionRecorder:
    """Records user actions on a Playwright page as Action objects.

    Uses page.expose_function so JS running in the browser can push events
    back into Python synchronously on each interaction.
    """

    def __init__(
        self,
        page: Page,
        task_id: str,
        output_dir: Path,
        on_action: Callable[[Action], None] | None = None,
    ) -> None:
        self._page = page
        self._task_id = task_id
        self._output_dir = output_dir
        self._on_action = on_action
        self._actions: list[Action] = []
        self._step = 0
        self._last_type_time: float = 0.0
        self._last_type_selector: str | None = None
        self._last_hover_element: str | None = None
        self._last_hover_time: float = 0.0
        self._pending_type: dict | None = None
        self._lock = asyncio.Lock()

    async def attach(self) -> None:
        """Expose the callback and inject tracking JS into every page load."""
        await self._page.expose_function("__recordAction__", self._handle_raw_event)
        await self._page.add_init_script(_INJECT_JS)
        # Inject into the already-loaded page as well
        try:
            await self._page.evaluate(_INJECT_JS)
        except Exception:
            pass

    async def _handle_raw_event(self, raw: dict) -> None:
        """Called from JS; must not block the event loop for long."""
        action_type_str: str = raw.get("action_type", "")
        now = time.time()

        try:
            action_type = ActionType(action_type_str)
        except ValueError:
            return

        # Debounce type events: only flush when user pauses or switches element
        if action_type == ActionType.TYPE:
            selector = raw.get("selector")
            value = raw.get("value") or ""
            # Ignore empty inputs and [ENTER] unless preceded by type event
            same_element = selector == self._last_type_selector
            if same_element and value and value != "[ENTER]":
                self._pending_type = raw
                self._last_type_time = now
                return
            # Flush previous pending type if switching elements
            if self._pending_type and not same_element:
                await self._flush_pending_type()
            self._pending_type = raw
            self._last_type_time = now
            self._last_type_selector = selector
            return

        # Flush any buffered type before processing other events
        if self._pending_type:
            await self._flush_pending_type()

        if action_type == ActionType.HOVER:
            element = raw.get("element", "")
            if (
                element == self._last_hover_element
                and now - self._last_hover_time < _HOVER_COOLDOWN_SECONDS
            ):
                return
            self._last_hover_element = element
            self._last_hover_time = now

        await self._record(action_type, raw, now)

    async def _flush_pending_type(self) -> None:
        if not self._pending_type:
            return
        raw = self._pending_type
        self._pending_type = None
        now = time.time()
        await self._record(ActionType.TYPE, raw, now)

    async def _record(self, action_type: ActionType, raw: dict, timestamp: float) -> None:
        async with self._lock:
            self._step += 1
            step = self._step

        screenshot_file = await capture(self._page, step, self._task_id, self._output_dir)

        x = raw.get("x")
        y = raw.get("y")
        coords: tuple[int, int] | None = (int(x), int(y)) if x is not None and y is not None else None

        action = Action(
            step=step,
            action_type=action_type,
            element=raw.get("element", "알 수 없는 요소"),
            value=raw.get("value") or None,
            screenshot=screenshot_file,
            timestamp=timestamp,
            selector=raw.get("selector") or None,
            coordinates=coords,
        )

        async with self._lock:
            self._actions.append(action)

        if self._on_action:
            self._on_action(action)

    async def flush(self) -> None:
        """Flush any buffered type event before saving the trace."""
        if self._pending_type:
            await self._flush_pending_type()

    @property
    def actions(self) -> list[Action]:
        return list(self._actions)
