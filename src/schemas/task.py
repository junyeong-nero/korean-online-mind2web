from __future__ import annotations

import time
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class ActionType(str, Enum):
    CLICK = "click"
    TYPE = "type"
    SELECT = "select"
    SCROLL = "scroll"
    HOVER = "hover"


class Action(BaseModel):
    step: int = Field(ge=1)
    action_type: ActionType
    element: str = Field(min_length=1, description="UI 요소 설명 (한국어)")
    value: str | None = None
    screenshot: str = Field(min_length=1)
    timestamp: float = Field(default_factory=time.time)
    selector: str | None = None
    coordinates: tuple[int, int] | None = None

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("timestamp must be a positive unix timestamp")
        return v

    @model_validator(mode="after")
    def value_required_for_type_action(self) -> "Action":
        if self.action_type == ActionType.TYPE and not self.value:
            raise ValueError("value is required for TYPE actions")
        return self


class TaskDefinition(BaseModel):
    task_id: str = Field(min_length=1, pattern=r"^kr-[\w-]+$")
    website: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    task: str = Field(min_length=1, description="한국어 명령")
    task_en: str = Field(min_length=1, description="영어 번역")
    level: Literal["easy", "medium", "hard"]
    url: str = Field(min_length=1)

    @field_validator("url")
    @classmethod
    def url_must_start_with_http(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("url must start with http:// or https://")
        return v


class Trace(BaseModel):
    task_id: str
    website: str
    domain: str
    task: str
    task_en: str
    level: str
    actions: list[Action] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def actions_must_have_sequential_steps(self) -> "Trace":
        for i, action in enumerate(self.actions):
            if action.step != i + 1:
                raise ValueError(
                    f"Action at index {i} has step={action.step}, expected {i + 1}"
                )
        return self

    @classmethod
    def from_task_definition(cls, task: TaskDefinition) -> "Trace":
        return cls(
            task_id=task.task_id,
            website=task.website,
            domain=task.domain,
            task=task.task,
            task_en=task.task_en,
            level=task.level,
            actions=[],
            metadata={},
        )
