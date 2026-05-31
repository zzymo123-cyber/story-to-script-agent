from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .state import GateResult, StoryState


def safe_title(title: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|]+", "-", title).strip()
    return cleaned or "untitled-story"


def ensure_output_dir(output_root: Path, title: str) -> Path:
    output_dir = output_root / safe_title(title)
    for child in [
        output_dir,
        output_dir / "quality_reports",
        output_dir / "trial",
        output_dir / "script",
    ]:
        child.mkdir(parents=True, exist_ok=True)
    return output_dir


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def write_state_snapshot(state: StoryState) -> None:
    output_dir = Path(state["output_dir"])
    write_json(output_dir / "state.json", state)


def write_gate_report(state: StoryState, stage: str, result: GateResult) -> None:
    output_dir = Path(state["output_dir"])
    write_json(output_dir / "quality_reports" / f"{stage}.json", result)
    markdown = "\n".join(
        [
            f"# Quality Gate: {stage}",
            "",
            f"状态：{result['status']}",
            f"返回阶段：{result['return_to'] or '无'}",
            f"摘要：{result['summary']}",
            "",
            "## 问题",
            *[f"- {issue}" for issue in result["issues"]],
        ]
    )
    write_text(output_dir / "quality_reports" / f"{stage}.md", markdown)


def write_artifact(state: StoryState, key: str, content: str) -> None:
    output_dir = Path(state["output_dir"])
    mapping = {
        "type_detection": output_dir / "type_detection.md",
        "analysis": output_dir / "analysis.md",
        "outline": output_dir / "outline.md",
        "trial_script": output_dir / "trial" / "trial.md",
        "doctor_report": output_dir / "doctor_report.md",
        "characters": output_dir / "characters.md",
        "appearance": output_dir / "appearance.md",
        "locations": output_dir / "locations.md",
        "overview": output_dir / "overview.md",
    }
    path = mapping.get(key)
    if path is None:
        if key.startswith("script_ep"):
            path = output_dir / "script" / f"{key.removeprefix('script_')}.md"
        else:
            path = output_dir / f"{key}.md"
    write_text(path, content)


def persist_artifact_update(
    state: StoryState, key: str, content: str, stage: str
) -> dict[str, Any]:
    artifacts = dict(state.get("artifacts", {}))
    artifacts[key] = content
    next_state = dict(state)
    next_state["artifacts"] = artifacts
    next_state["stage"] = stage
    write_artifact(next_state, key, content)
    write_state_snapshot(next_state)
    return {"artifacts": artifacts, "stage": stage}
