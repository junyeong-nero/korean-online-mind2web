"""Export collected traces to HuggingFace Datasets format.

Usage:
    python scripts/export_hf.py
    python scripts/export_hf.py --push
    python scripts/export_hf.py --output-dir ./hf_export
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

_DATA_DIR = _PROJECT_ROOT / "data" / "raw"
_HF_REPO_ID = "junyeong-nero/korean-online-mind2web"


def load_all_traces(data_dir: Path) -> list[dict]:
    """Walk data/raw/ and load every trace.json found."""
    traces: list[dict] = []
    for trace_path in sorted(data_dir.rglob("trace.json")):
        try:
            with trace_path.open(encoding="utf-8") as f:
                trace = json.load(f)
            trace["_source_path"] = str(trace_path)
            traces.append(trace)
        except Exception as exc:
            print(f"Warning: could not load {trace_path}: {exc}")
    return traces


def flatten_trace(trace: dict) -> dict:
    """Convert a trace dict to a flat HuggingFace-compatible row."""
    actions = trace.get("actions", [])
    return {
        "task_id": trace.get("task_id", ""),
        "website": trace.get("website", ""),
        "domain": trace.get("domain", ""),
        "task": trace.get("task", ""),
        "task_en": trace.get("task_en", ""),
        "level": trace.get("level", ""),
        "num_steps": len(actions),
        "actions": json.dumps(actions, ensure_ascii=False),
        "metadata": json.dumps(trace.get("metadata", {}), ensure_ascii=False),
    }


def split_dataset(
    rows: list[dict],
    train_ratio: float = 0.8,
    dev_ratio: float = 0.1,
) -> dict[str, list[dict]]:
    """Split rows into train/dev/test at 8:1:1."""
    n = len(rows)
    train_end = int(n * train_ratio)
    dev_end = train_end + int(n * dev_ratio)
    return {
        "train": rows[:train_end],
        "dev": rows[train_end:dev_end],
        "test": rows[dev_end:],
    }


def export(
    data_dir: Path = _DATA_DIR,
    push_to_hub: bool = False,
    output_dir: Path | None = None,
) -> None:
    try:
        from datasets import Dataset, DatasetDict
    except ImportError:
        print("Error: 'datasets' package not installed. Run: pip install datasets")
        sys.exit(1)

    from src.hf.features import TRACE_FEATURES

    print(f"Loading traces from {data_dir} …")
    raw_traces = load_all_traces(data_dir)

    if not raw_traces:
        print("No traces found. Run the collection pipeline first.")
        sys.exit(1)

    rows = [flatten_trace(t) for t in raw_traces]
    splits = split_dataset(rows)

    print(f"Loaded {len(rows)} traces → train={len(splits['train'])}, dev={len(splits['dev'])}, test={len(splits['test'])}")

    dataset_dict = DatasetDict({
        split: Dataset.from_list(data, features=TRACE_FEATURES)
        for split, data in splits.items()
    })

    if output_dir:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        dataset_dict.save_to_disk(str(out))
        print(f"Saved to {out}")

    if push_to_hub:
        print(f"Pushing to HuggingFace Hub: {_HF_REPO_ID} …")
        dataset_dict.push_to_hub(_HF_REPO_ID)
        print(f"Upload complete: https://huggingface.co/datasets/{_HF_REPO_ID}")
    else:
        print("Dry run complete (use --push to upload to HuggingFace Hub).")
        for split, ds in dataset_dict.items():
            print(f"  {split}: {len(ds)} rows")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="export_hf",
        description="Export collected traces to HuggingFace Datasets format",
    )
    parser.add_argument(
        "--push",
        action="store_true",
        default=False,
        help=f"Push to HuggingFace Hub ({_HF_REPO_ID})",
    )
    parser.add_argument(
        "--output-dir",
        metavar="DIR",
        default=None,
        help="Save dataset to local directory",
    )
    parser.add_argument(
        "--data-dir",
        metavar="DIR",
        default=str(_DATA_DIR),
        help="Path to data/raw directory (default: %(default)s)",
    )
    args = parser.parse_args()

    export(
        data_dir=Path(args.data_dir),
        push_to_hub=args.push,
        output_dir=Path(args.output_dir) if args.output_dir else None,
    )


if __name__ == "__main__":
    main()
