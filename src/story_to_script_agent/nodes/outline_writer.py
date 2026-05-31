from __future__ import annotations

import re
from typing import Any

from ..io_utils import persist_artifact_update
from ..llm import LLMClient
from ..skill_loader import SkillLoader
from ..state import StoryState


def write_outline(
    state: StoryState, skill_loader: SkillLoader, llm: LLMClient
) -> dict[str, Any]:
    prompt = skill_loader.agent_prompt("outline-writer")
    user_prompt = "\n\n".join(
        [
            f"故事标题：{state['title']}",
            "类型检测结果：",
            state.get("artifacts", {}).get("type_detection", ""),
            "分析产物：",
            state.get("artifacts", {}).get("analysis", ""),
        ]
    )
    content = llm.generate("outline_writer", skill_loader.core_context(), prompt + "\n\n" + user_prompt)
    update = persist_artifact_update(state, "outline", content, "outline_writer")
    update["total_episodes"] = max(1, len(re.findall(r"第\s*\d+\s*集", content)))
    return update
