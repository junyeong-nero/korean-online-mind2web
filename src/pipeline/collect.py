from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

import yaml

from src.collector.browser import BrowserSession
from src.collector.recorder import ActionRecorder
from src.pipeline.postprocess import PostProcessor
from src.schemas.task import Action, TaskDefinition, Trace

_PROJECT_ROOT = Path(__file__).parent.parent.parent
_TASKS_DIR = _PROJECT_ROOT / "tasks"
_DATA_DIR = _PROJECT_ROOT / "data" / "raw"

_DOMAIN_FILE_MAP: dict[str, str] = {
    "ecommerce": "ecommerce.yaml",
    "e-commerce": "ecommerce.yaml",
    "finance": "finance.yaml",
    "food_delivery": "food_delivery.yaml",
    "food-delivery": "food_delivery.yaml",
    "maps": "maps.yaml",
    "government": "government.yaml",
    "entertainment": "entertainment.yaml",
    "jobs": "jobs.yaml",
    "portal": "portal.yaml",
    "realestate": "realestate.yaml",
    "real-estate": "realestate.yaml",
    "travel": "travel.yaml",
}


class CollectionPipeline:
    """Orchestrates loading tasks, running the browser, and saving traces."""

    def __init__(
        self,
        tasks_dir: Path = _TASKS_DIR,
        data_dir: Path = _DATA_DIR,
        headless: bool = False,
    ) -> None:
        self._tasks_dir = tasks_dir
        self._data_dir = data_dir
        self._headless = headless
        self._post = PostProcessor(data_dir)

    def load_tasks(self, domain: str) -> list[TaskDefinition]:
        """Load all task definitions for the given domain from YAML."""
        filename = _DOMAIN_FILE_MAP.get(domain.lower())
        if filename is None:
            raise ValueError(
                f"Unknown domain '{domain}'. "
                f"Available: {sorted(_DOMAIN_FILE_MAP.keys())}"
            )
        yaml_path = self._tasks_dir / filename
        if not yaml_path.exists():
            raise FileNotFoundError(f"Task file not found: {yaml_path}")

        with yaml_path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f)

        return [TaskDefinition(**t) for t in data.get("tasks", [])]

    def load_task_by_id(self, task_id: str) -> TaskDefinition:
        """Find a single task across all YAML files."""
        for yaml_path in self._tasks_dir.glob("*.yaml"):
            with yaml_path.open(encoding="utf-8") as f:
                data = yaml.safe_load(f)
            for t in data.get("tasks", []):
                if t.get("task_id") == task_id:
                    return TaskDefinition(**t)
        raise ValueError(f"Task '{task_id}' not found in any YAML file.")

    def list_all_tasks(self) -> list[TaskDefinition]:
        """Return every task definition across all YAML files."""
        all_tasks: list[TaskDefinition] = []
        for yaml_path in sorted(self._tasks_dir.glob("*.yaml")):
            with yaml_path.open(encoding="utf-8") as f:
                data = yaml.safe_load(f)
            for t in data.get("tasks", []):
                all_tasks.append(TaskDefinition(**t))
        return all_tasks

    async def run(self, task_id: str) -> Trace | None:
        """Open browser for a single task, wait for human to complete, then save."""
        task = self.load_task_by_id(task_id)
        task_dir = self._data_dir / task_id
        task_dir.mkdir(parents=True, exist_ok=True)

        trace = Trace.from_task_definition(task)

        print(f"\n{'='*60}")
        print(f"태스크: {task.task}")
        print(f"사이트: {task.url}")
        print(f"난이도: {task.level}")
        print(f"{'='*60}")
        print("브라우저가 열립니다. 태스크를 수행하세요.")
        print("완료되면 이 터미널에서 Enter 키를 누르세요.\n")

        session = BrowserSession(headless=self._headless)
        page = await session.start()

        recorder = ActionRecorder(
            page=page,
            task_id=task_id,
            output_dir=task_dir,
            on_action=self._print_action,
        )
        await recorder.attach()

        try:
            await page.goto(task.url, wait_until="domcontentloaded", timeout=30_000)
        except Exception as exc:
            print(f"Warning: navigation error: {exc}")

        # Wait for human input without blocking the event loop
        await asyncio.get_event_loop().run_in_executor(None, input, "\n[Enter]를 눌러 수집을 완료하세요... ")

        await recorder.flush()
        await session.stop()

        actions = recorder.actions
        if not actions:
            print("경고: 기록된 액션이 없습니다.")
            return None

        # Re-number steps to ensure sequential order (recorder may have gaps
        # if events were dropped during debounce)
        renumbered: list[Action] = []
        for i, action in enumerate(actions):
            renumbered.append(
                Action(**{**action.model_dump(), "step": i + 1})
            )

        trace = Trace(
            **{
                **trace.model_dump(),
                "actions": [a.model_dump() for a in renumbered],
                "metadata": {
                    "annotator": "human",
                    "num_steps": len(renumbered),
                    "collected_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "browser": "Chromium (Playwright)",
                },
            }
        )

        cleaned_trace, errors = self._post.run(trace)

        if errors:
            print("\n검증 오류:")
            for err in errors:
                print(f"  - {err}")
        else:
            print(f"\n검증 통과: {len(cleaned_trace.actions)}개 액션")

        trace_path = task_dir / "trace.json"
        trace_path.write_text(
            json.dumps(cleaned_trace.model_dump(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"저장 완료: {trace_path}")
        return cleaned_trace

    async def run_domain(self, domain: str) -> list[Trace]:
        """Run collection for every task in the given domain sequentially."""
        tasks = self.load_tasks(domain)
        results: list[Trace] = []
        for task in tasks:
            print(f"\n다음 태스크: {task.task_id}")
            trace = await self.run(task.task_id)
            if trace:
                results.append(trace)
        return results

    @staticmethod
    def _print_action(action: Action) -> None:
        marker = {
            "click": "🖱",
            "type": "⌨",
            "select": "📋",
            "scroll": "↕",
            "hover": "👆",
        }.get(action.action_type.value, "•")
        value_str = f" → '{action.value}'" if action.value else ""
        print(f"  {marker} [{action.step:03d}] {action.action_type.value:6s} | {action.element}{value_str}")
