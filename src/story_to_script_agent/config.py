from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SKILL_ROOT = Path("/Users/shuini/.codex/skills/story-to-script")


@dataclass(frozen=True)
class AgentConfig:
    skill_root: Path
    output_root: Path
    checkpoint_db: Path
    model: str


def load_config() -> AgentConfig:
    output_root = Path(
        os.getenv("STORY_AGENT_OUTPUT_ROOT", str(PROJECT_ROOT / "outputs"))
    ).expanduser()
    checkpoint_db = Path(
        os.getenv("STORY_AGENT_CHECKPOINT_DB", str(output_root / "checkpoints.sqlite"))
    ).expanduser()
    return AgentConfig(
        skill_root=Path(
            os.getenv("STORY_AGENT_SKILL_ROOT", str(DEFAULT_SKILL_ROOT))
        ).expanduser(),
        output_root=output_root,
        checkpoint_db=checkpoint_db,
        model=os.getenv("STORY_AGENT_MODEL", "gpt-4.1-mini"),
    )
