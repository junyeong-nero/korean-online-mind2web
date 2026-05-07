from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
import yaml

from scripts import validate_tasks


def _write_tasks(path: Path, tasks: list[dict]) -> None:
    path.write_text(yaml.safe_dump({"tasks": tasks}, allow_unicode=True), encoding="utf-8")


def _task(task_id: str = "kr-sample-001", task: str = "검색 결과를 확인해줘.") -> dict:
    return {
        "task_id": task_id,
        "website": "example.com",
        "domain": "sample",
        "task": task,
        "task_en": "Check search results.",
        "level": "easy",
        "url": "https://example.com",
    }


def test_repository_tasks_load_and_validate_schema() -> None:
    loaded = validate_tasks.load_yaml_tasks(Path("tasks"))

    assert len(loaded) == 500
    schema_results = validate_tasks.validate_schema(loaded)
    assert [r for r in schema_results if r.severity == "error"] == []


def test_duplicate_task_id_is_error(tmp_path: Path) -> None:
    _write_tasks(tmp_path / "a.yaml", [_task("kr-dupe-001"), _task("kr-dupe-001")])

    report = validate_tasks.build_report(validate_tasks.validate_tasks(tmp_path))

    duplicate_errors = [i for i in report["items"] if i["code"] == "duplicate_task_id"]
    assert len(duplicate_errors) == 2
    assert report["summary"]["error"] == 2


@pytest.mark.parametrize(
    ("text", "expected_severity", "expected_code"),
    [
        ("로그인한 뒤 내 주문 내역을 확인해줘.", "blocked", "login_required"),
        ("휴대폰 본인인증을 완료하고 증명서를 발급해줘.", "blocked", "identity_verification_required"),
        ("내 주변 가장 가까운 약국을 찾아줘.", "blocked", "personal_location_required"),
        ("가장 저렴한 항공권을 예약해줘.", "blocked", "transactional_action"),
        ("오늘 현재 상영 중인 최신 영화를 확인해줘.", "warning", "relative_time_dependency"),
        ("검색한 뒤 별점 높은 순으로 정렬하고 리뷰 많은 순 필터를 적용해줘.", "warning", "uncertain_ui_requirement"),
    ],
)
def test_feasibility_keywords_are_classified(text: str, expected_severity: str, expected_code: str) -> None:
    result = validate_tasks.classify_feasibility(_task(task=text))

    assert any(i.severity == expected_severity and i.code == expected_code for i in result.issues)


def test_strict_exits_nonzero_for_blocked_or_error(tmp_path: Path) -> None:
    _write_tasks(tmp_path / "tasks.yaml", [_task(task="로그인 후 결제해줘.")])

    assert validate_tasks.run(["--tasks-dir", str(tmp_path), "--strict"]) == 1


def test_default_mode_does_not_check_urls(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write_tasks(tmp_path / "tasks.yaml", [_task()])

    def fail_if_called(url: str, timeout: float = 5.0):  # pragma: no cover - should not run
        raise AssertionError("network check should not run by default")

    monkeypatch.setattr(validate_tasks, "check_url", fail_if_called)

    assert validate_tasks.run(["--tasks-dir", str(tmp_path)]) == 0


def test_check_urls_adds_unreachable_url_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write_tasks(tmp_path / "tasks.yaml", [_task()])

    monkeypatch.setattr(
        validate_tasks,
        "check_url",
        lambda url, timeout=5.0: validate_tasks.UrlCheckResult(ok=False, status=404),
    )

    report = validate_tasks.build_report(validate_tasks.validate_tasks(tmp_path, check_urls=True))

    assert any(item["code"] == "url_unreachable" for item in report["items"])
    assert report["summary"]["error"] == 1


def test_json_output_is_machine_readable(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_tasks(tmp_path / "tasks.yaml", [_task()])

    assert validate_tasks.run(["--tasks-dir", str(tmp_path), "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["total_tasks"] == 1
    assert payload["items"] == []
