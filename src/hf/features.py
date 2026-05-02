from __future__ import annotations

from datasets import Features, Sequence, Value


TASK_FEATURES = Features({
    "task_id": Value("string"),
    "website": Value("string"),
    "domain": Value("string"),
    "task": Value("string"),
    "task_en": Value("string"),
    "level": Value("string"),
    "url": Value("string"),
})

TRACE_FEATURES = Features({
    "task_id": Value("string"),
    "website": Value("string"),
    "domain": Value("string"),
    "task": Value("string"),
    "task_en": Value("string"),
    "level": Value("string"),
    "num_steps": Value("int32"),
    "actions": Value("string"),   # JSON-serialised list[Action]
    "metadata": Value("string"),  # JSON-serialised dict
})
