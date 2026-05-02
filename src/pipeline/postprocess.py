from __future__ import annotations

import io
from pathlib import Path

from PIL import Image

from src.schemas.task import Action, Trace
from src.utils.pii import PIIRemover

_JPEG_QUALITY = 85
_MIN_STEPS = 2

_remover = PIIRemover()


class PostProcessor:
    """Cleans and validates a collected trace."""

    def __init__(self, data_root: Path) -> None:
        self._data_root = data_root

    def remove_pii(self, trace: Trace) -> Trace:
        """Return a new Trace with PII scrubbed from all action value fields."""
        cleaned_actions = [
            Action(
                **{
                    **action.model_dump(),
                    "value": _remover.clean(action.value) if action.value else action.value,
                }
            )
            for action in trace.actions
        ]
        return Trace(
            **{
                **trace.model_dump(),
                "actions": [a.model_dump() for a in cleaned_actions],
            }
        )

    def compress_screenshots(self, task_id: str) -> list[Path]:
        """Re-compress PNG screenshots to JPEG quality 85 in-place.

        Returns a list of paths that were successfully compressed.
        """
        task_dir = self._data_root / task_id
        if not task_dir.exists():
            return []

        compressed: list[Path] = []
        for png_path in sorted(task_dir.glob(f"{task_id}_step_*.png")):
            try:
                img = Image.open(png_path)
                buffer = io.BytesIO()
                img.convert("RGB").save(buffer, format="JPEG", quality=_JPEG_QUALITY, optimize=True)
                buffer.seek(0)
                jpeg_path = png_path.with_suffix(".jpg")
                jpeg_path.write_bytes(buffer.read())
                png_path.unlink()
                compressed.append(jpeg_path)
            except Exception as exc:
                print(f"Warning: could not compress {png_path}: {exc}")

        return compressed

    def validate_trace(self, trace: Trace, task_dir: Path) -> list[str]:
        """Return a list of validation error strings (empty means valid)."""
        errors: list[str] = []

        if len(trace.actions) < _MIN_STEPS:
            errors.append(
                f"Trace has only {len(trace.actions)} step(s); minimum is {_MIN_STEPS}."
            )

        for action in trace.actions:
            screenshot_path = task_dir / action.screenshot
            # Also check .jpg if .png was compressed
            jpg_path = screenshot_path.with_suffix(".jpg")
            if not screenshot_path.exists() and not jpg_path.exists():
                errors.append(
                    f"Step {action.step}: screenshot '{action.screenshot}' not found."
                )

        return errors

    def run(self, trace: Trace) -> tuple[Trace, list[str]]:
        """Full post-processing pipeline: PII removal → validation.

        Returns (cleaned_trace, validation_errors).
        """
        cleaned = self.remove_pii(trace)
        task_dir = self._data_root / trace.task_id
        errors = self.validate_trace(cleaned, task_dir)
        return cleaned, errors
