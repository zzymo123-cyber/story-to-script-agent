from __future__ import annotations

import re
from typing import Any

from ..io_utils import persist_artifact_update
from ..llm import LLMClient
from ..skill_loader import SkillLoader
from ..state import StoryState


def detect_type(
    state: StoryState, skill_loader: SkillLoader, llm: LLMClient
) -> dict[str, Any]:
    prompt = skill_loader.agent_prompt("type-detector")
    user_prompt = "\n\n".join(
        [
            f"故事标题：{state['title']}",
            "请按 type-detector 输出模板判断类型。",
            "原文：",
            state.get("story_text", ""),
        ]
    )
    content = llm.generate("type_detector", skill_loader.core_context(), prompt + "\n\n" + user_prompt)
    genre = "悬疑" if re.search(r"主类型[：:]\s*[*]{0,2}悬疑", content) else "世情"
    update = persist_artifact_update(state, "type_detection", content, "type_detector")
    update["genre"] = genre
    return update
