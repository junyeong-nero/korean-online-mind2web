"""Korean Online Mind2Web — quick-start entry point.

For full usage, use the CLI scripts:

    # List all available tasks
    python scripts/collect.py --list

    # Collect a single task
    python scripts/collect.py --task-id kr-coupang-001

    # Collect all tasks in a domain
    python scripts/collect.py --domain ecommerce

    # Export collected traces to HuggingFace format
    python scripts/export_hf.py
    python scripts/export_hf.py --push
"""
from __future__ import annotations


def main() -> None:
    print("Korean Online Mind2Web")
    print("=" * 40)
    print()
    print("사용법 (Usage):")
    print()
    print("  태스크 목록 확인:")
    print("    python scripts/collect.py --list")
    print()
    print("  단일 태스크 수집:")
    print("    python scripts/collect.py --task-id kr-coupang-001")
    print()
    print("  도메인 전체 수집:")
    print("    python scripts/collect.py --domain ecommerce")
    print()
    print("  HuggingFace 내보내기:")
    print("    python scripts/export_hf.py")
    print("    python scripts/export_hf.py --push")
    print()
    print("지원 도메인: ecommerce, finance, food_delivery, maps, government")


if __name__ == "__main__":
    main()
