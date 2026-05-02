"""CLI entry point for the Korean Online Mind2Web collection pipeline.

Usage:
    python scripts/collect.py --task-id kr-coupang-001
    python scripts/collect.py --domain ecommerce
    python scripts/collect.py --list
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

# Ensure project root is on sys.path when run as a script
_PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from src.pipeline.collect import CollectionPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="collect",
        description="Korean Online Mind2Web — human-in-the-loop trace collector",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--task-id",
        metavar="TASK_ID",
        help="Collect a single task by ID (e.g. kr-coupang-001)",
    )
    group.add_argument(
        "--domain",
        metavar="DOMAIN",
        help="Collect all tasks in a domain (ecommerce | finance | food_delivery | maps | government)",
    )
    group.add_argument(
        "--list",
        action="store_true",
        dest="list_tasks",
        help="List all available tasks and exit",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        default=False,
        help="Run browser in headless mode (not recommended for human-in-the-loop)",
    )
    return parser


async def async_main(args: argparse.Namespace) -> int:
    pipeline = CollectionPipeline(headless=args.headless)

    if args.list_tasks:
        tasks = pipeline.list_all_tasks()
        if not tasks:
            print("No tasks found.")
            return 0
        col_w = max(len(t.task_id) for t in tasks) + 2
        print(f"\n{'TASK_ID':<{col_w}} {'DOMAIN':<20} {'LEVEL':<8} TASK")
        print("-" * (col_w + 20 + 8 + 60))
        for t in tasks:
            task_preview = t.task[:55] + "…" if len(t.task) > 55 else t.task
            print(f"{t.task_id:<{col_w}} {t.domain:<20} {t.level:<8} {task_preview}")
        print(f"\nTotal: {len(tasks)} tasks\n")
        return 0

    if args.task_id:
        trace = await pipeline.run(args.task_id)
        return 0 if trace else 1

    if args.domain:
        traces = await pipeline.run_domain(args.domain)
        print(f"\n완료: {len(traces)}개 트레이스 수집됨")
        return 0

    return 0


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    sys.exit(asyncio.run(async_main(args)))


if __name__ == "__main__":
    main()
