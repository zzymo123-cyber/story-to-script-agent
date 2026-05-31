from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SkillLoader:
    root: Path

    def read(self, relative_path: str) -> str:
        path = self.root / relative_path
        if not path.exists():
            raise FileNotFoundError(f"Skill document not found: {path}")
        return path.read_text(encoding="utf-8")

    def core_context(self) -> str:
        return "\n\n".join(
            [
                "# SKILL.md\n" + self.read("SKILL.md"),
                "# workflow.md\n" + self.read("workflow.md"),
            ]
        )

    def agent_prompt(self, agent_name: str) -> str:
        return self.read(f"agents/{agent_name}.md")

    def asset_template(self, asset_name: str) -> str:
        return self.read(f"assets/{asset_name}.md")

    def analyst_agent_for_genre(self, genre: str | None) -> str:
        if genre and "悬疑" in genre:
            return "suspense-analyst"
        return "worldly-drama-analyst"

    def doctor_agent_for_genre(self, genre: str | None) -> str:
        if genre and "悬疑" in genre:
            return "suspense-script-doctor"
        return "worldly-script-doctor"
