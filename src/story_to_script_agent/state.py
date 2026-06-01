from __future__ import annotations

from typing import Any, Literal, TypedDict

from typing_extensions import NotRequired


GateStatus = Literal["PASS", "FAIL", "NEEDS_USER"]


class GateResult(TypedDict):
    status: GateStatus
    stage: str
    issues: list[str]
    return_to: str | None
    summary: str


class StoryState(TypedDict):
    story_path: str
    title: str
    output_dir: str
    genre: str | None
    stage: str
    confirmations: dict[str, Any]
    artifacts: dict[str, Any]
    gate_results: dict[str, GateResult]
    retry_counts: dict[str, int]
    risks: list[str]
    current_episode: int
    total_episodes: int
    story_text: NotRequired[str]
    status: NotRequired[str]
    failure_reason: NotRequired[str]


def initial_state(story_path: str, title: str, output_dir: str) -> StoryState:
    return {
        "story_path": story_path,
        "title": title,
        "output_dir": output_dir,
        "genre": None,
        "stage": "initialized",
        "confirmations": {},
        "artifacts": {},
        "gate_results": {},
        "retry_counts": {},
        "risks": [],
        "current_episode": 0,
        "total_episodes": 0,
    }
