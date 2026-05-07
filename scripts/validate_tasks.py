"""Validate Korean Online Mind2Web task definitions.

The default mode is intentionally offline and static. URL reachability is checked
only when ``--check-urls`` is provided.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Literal

import yaml
from pydantic import ValidationError

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.schemas.task import TaskDefinition  # noqa: E402

Severity = Literal["error", "blocked", "warning"]


@dataclass(frozen=True)
class LoadedTask:
    raw: dict[str, Any]
    source_path: Path
    index: int

    @property
    def task_id(self) -> str:
        value = self.raw.get("task_id")
        return str(value) if value is not None else f"<missing:{self.source_path.name}:{self.index}>"


@dataclass(frozen=True)
class ValidationIssue:
    severity: Severity
    code: str
    message: str
    task_id: str | None = None
    source_path: str | None = None
    field: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
            "task_id": self.task_id,
            "source_path": self.source_path,
            "field": self.field,
        }.items() if v is not None}


@dataclass
class TaskValidationResult:
    task: LoadedTask
    task_model: TaskDefinition | None = None
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def severity(self) -> str:
        if any(i.severity == "error" for i in self.issues):
            return "error"
        if any(i.severity == "blocked" for i in self.issues):
            return "blocked"
        if any(i.severity == "warning" for i in self.issues):
            return "warning"
        return "pass"


@dataclass(frozen=True)
class UrlCheckResult:
    ok: bool
    status: int | None = None
    error: str | None = None


LOGIN_PATTERNS = (
    "로그인", "로그인을", "로그인한", "회원가입", "sign in", "log in", "login", "account",
    "내 계정", "마이페이지", "주문 내역", "찜한", "즐겨찾기",
)
IDENTITY_PATTERNS = (
    "본인인증", "본인 인증", "휴대폰 인증", "공동인증서", "공인인증서", "간편인증",
    "인증서", "실명인증", "verify identity", "identity verification",
)
LOCATION_PATTERNS = (
    "내 주변", "내 근처", "가까운", "현재 위치", "현위치", "주변의", "near me", "my location",
)
TRANSACTION_PATTERNS = (
    "결제", "구매", "주문해", "예약해", "예매해", "신청해", "가입해", "발급해", "제출해",
    "장바구니에 담", "장바구니", "수강신청", "지원해", "이체", "송금", "payment", "book ",
    "reserve", "apply", "issue", "submit", "add to cart", "checkout",
)
RELATIVE_TIME_PATTERNS = (
    "오늘", "내일", "모레", "이번 주", "이번주", "이번 주말", "이번달", "현재", "지금",
    "진행 중", "최신", "최근", "현재성", "today", "tomorrow", "this week", "current",
    "currently", "latest", "recent",
)
UNCERTAIN_UI_PATTERNS = (
    "정렬", "순으로", "필터", "필터링", "별점", "평점", "리뷰 많은", "리뷰 개수", "할인율",
    "가장 높은", "가장 낮은", "최저가", "최고가", "낮은 순", "높은 순", "인기순",
    "sort", "filter", "rating", "review", "highest", "lowest", "most reviewed",
)


def _contains_any(text: str, patterns: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(pattern.lower() in lowered for pattern in patterns)


def _task_text(raw: dict[str, Any]) -> str:
    return "\n".join(str(raw.get(key, "")) for key in ("task", "task_en"))


def load_yaml_tasks(tasks_dir: Path) -> list[LoadedTask]:
    """Load all task entries from ``*.yaml`` files without schema coercion."""
    loaded: list[LoadedTask] = []
    for path in sorted(tasks_dir.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        tasks = data.get("tasks", [])
        if not isinstance(tasks, list):
            # Represent malformed file-level shape as one pseudo task so it is reported.
            loaded.append(LoadedTask({"task_id": f"<invalid:{path.name}>", "__file_error__": "tasks must be a list"}, path, 0))
            continue
        for index, raw in enumerate(tasks):
            if isinstance(raw, dict):
                loaded.append(LoadedTask(raw, path, index))
            else:
                loaded.append(LoadedTask({"task_id": f"<invalid:{path.name}:{index}>", "__entry_error__": "task entry must be a mapping"}, path, index))
    return loaded


def validate_schema(tasks: list[LoadedTask]) -> list[TaskValidationResult]:
    """Validate raw YAML tasks against ``TaskDefinition``."""
    results: list[TaskValidationResult] = []
    for loaded in tasks:
        issues: list[ValidationIssue] = []
        model: TaskDefinition | None = None
        if "__file_error__" in loaded.raw or "__entry_error__" in loaded.raw:
            issues.append(ValidationIssue(
                severity="error",
                code="yaml_shape_error",
                message=str(loaded.raw.get("__file_error__") or loaded.raw.get("__entry_error__")),
                task_id=loaded.task_id,
                source_path=str(loaded.source_path),
            ))
        else:
            try:
                model = TaskDefinition.model_validate(loaded.raw)
            except ValidationError as exc:
                for error in exc.errors():
                    field = ".".join(str(part) for part in error.get("loc", ())) or None
                    issues.append(ValidationIssue(
                        severity="error",
                        code="schema_error",
                        message=str(error.get("msg", "schema validation failed")),
                        task_id=loaded.task_id,
                        source_path=str(loaded.source_path),
                        field=field,
                    ))
        results.append(TaskValidationResult(task=loaded, task_model=model, issues=issues))
    return results


def _issue(severity: Severity, code: str, message: str, task: LoadedTask) -> ValidationIssue:
    return ValidationIssue(
        severity=severity,
        code=code,
        message=message,
        task_id=task.task_id,
        source_path=str(task.source_path),
    )


def classify_feasibility(task: LoadedTask | dict[str, Any]) -> TaskValidationResult:
    """Classify reproducibility risks for one task using conservative heuristics."""
    loaded = task if isinstance(task, LoadedTask) else LoadedTask(task, Path("<memory>"), 0)
    text = _task_text(loaded.raw)
    issues: list[ValidationIssue] = []

    if _contains_any(text, LOGIN_PATTERNS):
        issues.append(_issue("blocked", "login_required", "Task appears to require login/account-specific state.", loaded))
    if _contains_any(text, IDENTITY_PATTERNS):
        issues.append(_issue("blocked", "identity_verification_required", "Task appears to require identity or certificate verification.", loaded))
    if _contains_any(text, LOCATION_PATTERNS):
        issues.append(_issue("blocked", "personal_location_required", "Task depends on the operator's current/personal location.", loaded))
    if _contains_any(text, TRANSACTION_PATTERNS):
        issues.append(_issue("blocked", "transactional_action", "Task asks for a transaction, booking, application, issuance, submission, or cart action.", loaded))
    if _contains_any(text, RELATIVE_TIME_PATTERNS):
        issues.append(_issue("warning", "relative_time_dependency", "Task depends on relative/current/recent time-sensitive content.", loaded))
    if _contains_any(text, UNCERTAIN_UI_PATTERNS):
        issues.append(_issue("warning", "uncertain_ui_requirement", "Task assumes a sort/filter/ranking UI that may not be stable or present.", loaded))

    return TaskValidationResult(task=loaded, issues=issues)


def _duplicate_id_issues(results: list[TaskValidationResult]) -> None:
    by_id: dict[str, list[TaskValidationResult]] = defaultdict(list)
    for result in results:
        if result.task_model is not None:
            by_id[result.task_model.task_id].append(result)
    for task_id, duplicates in by_id.items():
        if len(duplicates) <= 1:
            continue
        for result in duplicates:
            result.issues.append(ValidationIssue(
                severity="error",
                code="duplicate_task_id",
                message=f"Duplicate task_id {task_id!r} appears {len(duplicates)} times.",
                task_id=task_id,
                source_path=str(result.task.source_path),
                field="task_id",
            ))


def check_url(url: str, timeout: float = 5.0) -> UrlCheckResult:
    """Check URL reachability with stdlib only."""
    headers = {"User-Agent": "korean-online-mind2web-task-validator/0.1"}
    for method in ("HEAD", "GET"):
        request = urllib.request.Request(url, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - user-provided task URLs are explicitly opt-in
                return UrlCheckResult(ok=True, status=response.status)
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in {405, 501}:
                continue
            return UrlCheckResult(ok=False, status=exc.code, error=str(exc))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if method == "HEAD":
                continue
            return UrlCheckResult(ok=False, error=str(exc))
    return UrlCheckResult(ok=False, error="unknown url check failure")


def _url_issue(result: TaskValidationResult, check: UrlCheckResult) -> ValidationIssue | None:
    url = result.task.raw.get("url")
    if check.ok:
        return None
    if check.status in {401, 403, 429}:
        return ValidationIssue(
            severity="warning",
            code="url_restricted",
            message=f"URL {url!r} returned HTTP {check.status}; it may block automated checks.",
            task_id=result.task.task_id,
            source_path=str(result.task.source_path),
            field="url",
        )
    detail = f"HTTP {check.status}" if check.status is not None else (check.error or "unreachable")
    return ValidationIssue(
        severity="error",
        code="url_unreachable",
        message=f"URL {url!r} appears unreachable: {detail}.",
        task_id=result.task.task_id,
        source_path=str(result.task.source_path),
        field="url",
    )


def validate_tasks(tasks_dir: Path, check_urls: bool = False, url_timeout: float = 5.0) -> list[TaskValidationResult]:
    loaded = load_yaml_tasks(tasks_dir)
    results = validate_schema(loaded)
    _duplicate_id_issues(results)

    by_task_id = {id(result.task): result for result in results}
    for loaded_task, result in [(r.task, r) for r in results if r.task_model is not None]:
        feasibility = classify_feasibility(loaded_task)
        by_task_id[id(loaded_task)].issues.extend(feasibility.issues)
        if check_urls:
            checked = check_url(result.task_model.url, timeout=url_timeout)
            issue = _url_issue(result, checked)
            if issue is not None:
                result.issues.append(issue)
    return results


def build_report(results: list[TaskValidationResult]) -> dict[str, Any]:
    status_counts = Counter(result.severity for result in results)
    issue_counts = Counter(issue.severity for result in results for issue in result.issues)
    domain_counts = Counter((result.task_model.domain if result.task_model else str(result.task.raw.get("domain", "<invalid>"))) for result in results)
    website_counts = Counter((result.task_model.website if result.task_model else str(result.task.raw.get("website", "<invalid>"))) for result in results)
    file_counts = Counter(str(result.task.source_path) for result in results)

    items = [issue.to_dict() for result in results for issue in result.issues]
    return {
        "summary": {
            "total_tasks": len(results),
            "pass": status_counts.get("pass", 0),
            "warning": status_counts.get("warning", 0),
            "blocked": status_counts.get("blocked", 0),
            "error": status_counts.get("error", 0),
            "issue_counts": {severity: issue_counts.get(severity, 0) for severity in ("error", "blocked", "warning")},
        },
        "files": dict(sorted(file_counts.items())),
        "domains": dict(sorted(domain_counts.items())),
        "websites": dict(sorted(website_counts.items())),
        "items": items,
    }


def _print_text_report(report: dict[str, Any]) -> None:
    summary = report["summary"]
    print("Task validation report")
    print(f"  total: {summary['total_tasks']}")
    print(f"  pass: {summary['pass']}  warning: {summary['warning']}  blocked: {summary['blocked']}  error: {summary['error']}")
    print("\nFiles:")
    for path, count in report["files"].items():
        print(f"  {path}: {count}")
    print("\nDomains:")
    for domain, count in report["domains"].items():
        print(f"  {domain}: {count}")
    if report["items"]:
        print("\nIssues:")
        for item in report["items"]:
            loc = item.get("source_path", "<unknown>")
            task_id = item.get("task_id", "<unknown>")
            print(f"  [{item['severity']}] {item['code']} {task_id} ({loc}): {item['message']}")
    else:
        print("\nIssues: none")


def _make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate task YAML files for schema and reproducible executability.")
    parser.add_argument("--tasks-dir", type=Path, default=_ROOT / "tasks", help="Directory containing task YAML files")
    parser.add_argument("--check-urls", action="store_true", help="Opt in to network URL reachability checks")
    parser.add_argument("--url-timeout", type=float, default=5.0, help="Per-request URL check timeout in seconds")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Report output format")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero when error, blocked, or warning tasks are present")
    return parser


def run(argv: list[str] | None = None) -> int:
    args = _make_parser().parse_args(argv)
    results = validate_tasks(args.tasks_dir, check_urls=args.check_urls, url_timeout=args.url_timeout)
    report = build_report(results)

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        _print_text_report(report)

    summary = report["summary"]
    if args.strict:
        return 1 if summary["error"] or summary["blocked"] or summary["warning"] else 0
    return 1 if summary["error"] else 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
