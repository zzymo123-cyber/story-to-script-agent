from __future__ import annotations

from typing import Any

from ..io_utils import persist_artifact_update
from ..llm import LLMClient
from ..skill_loader import SkillLoader
from ..state import StoryState


def run_script_doctor(
    state: StoryState, skill_loader: SkillLoader, llm: LLMClient
) -> dict[str, Any]:
    agent_name = skill_loader.doctor_agent_for_genre(state.get("genre"))
    prompt = skill_loader.agent_prompt(agent_name)
    scripts = "\n\n".join(
        value
        for key, value in state.get("artifacts", {}).items()
        if key.startswith("script_ep") and isinstance(value, str)
    )
    user_prompt = "\n\n".join(
        [
            "请执行 script doctor 审稿。",
            "类型检测：",
            state.get("artifacts", {}).get("type_detection", ""),
            "分析：",
            state.get("artifacts", {}).get("analysis", ""),
            "大纲：",
            state.get("artifacts", {}).get("outline", ""),
            "剧本：",
            scripts,
        ]
    )
    content = llm.generate("script_doctor", skill_loader.core_context(), prompt + "\n\n" + user_prompt)
    return persist_artifact_update(state, "doctor_report", content, "script_doctor")
