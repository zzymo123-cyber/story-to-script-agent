from __future__ import annotations

from typing import Any

from ..io_utils import persist_artifact_update
from ..llm import LLMClient
from ..skill_loader import SkillLoader
from ..state import StoryState


def write_trial_script(
    state: StoryState, skill_loader: SkillLoader, llm: LLMClient
) -> dict[str, Any]:
    prompt = skill_loader.agent_prompt("script-writer")
    user_prompt = "\n\n".join(
        [
            "请先试写第1集和一个中后段关键集；第一版可最小化输出。",
            "大纲：",
            state.get("artifacts", {}).get("outline", ""),
            "分析：",
            state.get("artifacts", {}).get("analysis", ""),
        ]
    )
    content = llm.generate("trial_script_writer", skill_loader.core_context(), prompt + "\n\n" + user_prompt)
    update = persist_artifact_update(state, "trial_script", content, "trial_script_writer")
    update["current_episode"] = 1
    return update


def write_batch_script(
    state: StoryState, skill_loader: SkillLoader, llm: LLMClient
) -> dict[str, Any]:
    prompt = skill_loader.agent_prompt("script-writer")
    user_prompt = "\n\n".join(
        [
            "请按已确认大纲批量生成第一版剧本；第一版框架允许先生成最小集数。",
            "试写反馈：",
            str(state.get("confirmations", {}).get("trial", {})),
            "大纲：",
            state.get("artifacts", {}).get("outline", ""),
        ]
    )
    content = llm.generate("batch_script_writer", skill_loader.core_context(), prompt + "\n\n" + user_prompt)
    update = persist_artifact_update(state, "script_ep01", content, "batch_script_writer")
    update["current_episode"] = 1
    return update
