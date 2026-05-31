from __future__ import annotations

from typing import Any

from ..io_utils import persist_artifact_update
from ..llm import LLMClient
from ..skill_loader import SkillLoader
from ..state import StoryState


def branch_analysis(
    state: StoryState, skill_loader: SkillLoader, llm: LLMClient
) -> dict[str, Any]:
    agent_name = skill_loader.analyst_agent_for_genre(state.get("genre"))
    prompt = skill_loader.agent_prompt(agent_name)
    user_prompt = "\n\n".join(
        [
            f"故事标题：{state['title']}",
            "类型检测结果：",
            state.get("artifacts", {}).get("type_detection", ""),
            "原文：",
            state.get("story_text", ""),
        ]
    )
    content = llm.generate("branch_analysis", skill_loader.core_context(), prompt + "\n\n" + user_prompt)
    return persist_artifact_update(state, "analysis", content, "branch_analysis")
