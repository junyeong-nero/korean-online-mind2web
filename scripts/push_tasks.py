"""Push 500 YAML task definitions to HuggingFace Hub.

Usage:
    python scripts/push_tasks.py --dry-run        # preview only
    python scripts/push_tasks.py                  # push to Hub
    python scripts/push_tasks.py --split-by domain
"""
from __future__ import annotations

import argparse
import glob
import random
import sys
from pathlib import Path

import yaml

_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_ROOT))

_HF_REPO_ID = "junyeong-nero/korean-online-mind2web"
_TASKS_DIR = _ROOT / "tasks"
_SEED = 42


def load_tasks(tasks_dir: Path) -> list[dict]:
    rows: list[dict] = []
    for path in sorted(tasks_dir.glob("*.yaml")):
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f)
        for task in data.get("tasks", []):
            rows.append({
                "task_id": task["task_id"],
                "website": task["website"],
                "domain": task["domain"],
                "task": task["task"],
                "task_en": task["task_en"],
                "level": task["level"],
                "url": task["url"],
            })
    return rows


def make_splits(rows: list[dict]) -> dict[str, list[dict]]:
    rng = random.Random(_SEED)
    shuffled = rows[:]
    rng.shuffle(shuffled)
    n = len(shuffled)
    train_end = int(n * 0.8)
    dev_end = train_end + int(n * 0.1)
    return {
        "train": shuffled[:train_end],
        "dev": shuffled[train_end:dev_end],
        "test": shuffled[dev_end:],
    }


def push(dry_run: bool = False) -> None:
    try:
        from datasets import Dataset, DatasetDict
    except ImportError:
        print("Error: pip install datasets")
        sys.exit(1)

    from src.hf.features import TASK_FEATURES

    rows = load_tasks(_TASKS_DIR)
    print(f"Loaded {len(rows)} tasks from {_TASKS_DIR}")

    splits = make_splits(rows)
    for name, split_rows in splits.items():
        print(f"  {name}: {len(split_rows)} tasks")

    dataset_dict = DatasetDict({
        name: Dataset.from_list(split_rows, features=TASK_FEATURES)
        for name, split_rows in splits.items()
    })

    if dry_run:
        print("\nDry run — not pushing. Use without --dry-run to upload.")
        print(dataset_dict)
        return

    print(f"\nPushing to {_HF_REPO_ID} …")
    dataset_dict.push_to_hub(
        _HF_REPO_ID,
        commit_message="Add 500 Korean web task definitions (v0.1)",
    )
    print(f"Done: https://huggingface.co/datasets/{_HF_REPO_ID}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Push task definitions to HuggingFace Hub")
    parser.add_argument("--dry-run", action="store_true", help="Preview without uploading")
    args = parser.parse_args()
    push(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
