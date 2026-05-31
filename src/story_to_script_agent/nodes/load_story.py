from __future__ import annotations

from pathlib import Path
from typing import Any

from ..io_utils import write_state_snapshot
from ..state import StoryState


def load_story(state: StoryState) -> dict[str, Any]:
    story_path = Path(state["story_path"]).expanduser()
    story_text = story_path.read_text(encoding="utf-8")
    next_state = dict(state)
    next_state["story_text"] = story_text
    next_state["stage"] = "load_story"
    next_state["status"] = "running"
    write_state_snapshot(next_state)
    return {"story_text": story_text, "stage": "load_story", "status": "running"}
