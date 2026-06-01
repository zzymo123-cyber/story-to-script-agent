from __future__ import annotations

from typing import Any

from ..io_utils import persist_artifact_update, write_state_snapshot
from ..skill_loader import SkillLoader
from ..state import StoryState


def write_outputs(state: StoryState, skill_loader: SkillLoader) -> dict[str, Any]:
    updates: dict[str, Any] = {"stage": "write_outputs", "status": "complete"}
    artifact_updates = dict(state.get("artifacts", {}))
    # Build a mutable next_state so each persist_artifact_update call sees
    # all previously added keys (not just the original state artifacts).
    next_state = dict(state)
    for key in ["characters", "appearance", "locations", "overview"]:
        if key not in artifact_updates:
            content = skill_loader.asset_template(f"{key}")
            artifact_updates[key] = content
            next_state["artifacts"] = artifact_updates
            persist_artifact_update(next_state, key, content, "write_outputs")
    next_state["artifacts"] = artifact_updates
    next_state["stage"] = "write_outputs"
    next_state["status"] = "complete"
    write_state_snapshot(next_state)
    updates["artifacts"] = artifact_updates
    return updates


def fail_stop(state: StoryState) -> dict[str, Any]:
    latest = next(reversed(state.get("gate_results", {}).values()), None)
    reason = latest["summary"] if latest else "Graph stopped by quality gate."
    next_state = dict(state)
    next_state["stage"] = "fail_stop"
    next_state["status"] = "failed"
    next_state["failure_reason"] = reason
    write_state_snapshot(next_state)
    return {"stage": "fail_stop", "status": "failed", "failure_reason": reason}
