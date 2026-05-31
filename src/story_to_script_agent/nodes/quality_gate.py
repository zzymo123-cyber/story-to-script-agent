from __future__ import annotations

import json
import re
from typing import Any

from ..io_utils import write_gate_report, write_state_snapshot
from ..llm import LLMClient
from ..skill_loader import SkillLoader
from ..state import GateResult, StoryState


RETURN_TO_BY_STAGE = {
    "type": "type_detector",
    "analysis": "branch_analysis",
    "outline": "outline_writer",
    "trial": "trial_script_writer",
    "doctor": "script_doctor",
    "final": "script_doctor",
}


def make_quality_gate(stage_name: str):
    def quality_gate(
        state: StoryState, skill_loader: SkillLoader, llm: LLMClient
    ) -> dict[str, Any]:
        gate_prompt = skill_loader.agent_prompt("quality-gate")
        artifact_text = "\n\n".join(
            f"# {key}\n{value}"
            for key, value in state.get("artifacts", {}).items()
            if isinstance(value, str)
        )
        user_prompt = "\n".join(
            [
                f"请执行 {stage_name} 阶段质量门。",
                "必须只输出 JSON，结构为：",
                '{"status":"PASS|FAIL|NEEDS_USER","stage":"...","issues":[],"return_to":null,"summary":"..."}',
                "",
                artifact_text,
            ]
        )
        raw = llm.generate(
            f"{stage_name}_quality_gate",
            skill_loader.core_context() + "\n\n" + gate_prompt,
            user_prompt,
        )
        result = parse_gate_result(raw, stage_name)
        gate_results = dict(state.get("gate_results", {}))
        gate_results[stage_name] = result
        next_state = dict(state)
        next_state["gate_results"] = gate_results
        next_state["stage"] = f"{stage_name}_quality_gate"
        if result["status"] == "FAIL" and not result["return_to"]:
            result["return_to"] = RETURN_TO_BY_STAGE.get(stage_name)
        write_gate_report(next_state, stage_name, result)
        write_state_snapshot(next_state)
        return {"gate_results": gate_results, "stage": f"{stage_name}_quality_gate"}

    return quality_gate


def parse_gate_result(raw: str, stage_name: str) -> GateResult:
    match = re.search(r"\{.*\}", raw, flags=re.S)
    if not match:
        return {
            "status": "NEEDS_USER",
            "stage": stage_name,
            "issues": ["质量门没有返回可解析 JSON。", raw[:500]],
            "return_to": None,
            "summary": "需要人工检查质量门输出。",
        }
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        return {
            "status": "NEEDS_USER",
            "stage": stage_name,
            "issues": [f"质量门 JSON 解析失败：{exc}", raw[:500]],
            "return_to": None,
            "summary": "需要人工检查质量门输出。",
        }
    status = data.get("status")
    if status not in {"PASS", "FAIL", "NEEDS_USER"}:
        status = "NEEDS_USER"
    issues = data.get("issues") or []
    if isinstance(issues, str):
        issues = [issues]
    return {
        "status": status,
        "stage": str(data.get("stage") or stage_name),
        "issues": [str(issue) for issue in issues],
        "return_to": data.get("return_to"),
        "summary": str(data.get("summary") or ""),
    }


def route_gate(stage_name: str):
    def route(state: StoryState) -> str:
        result = state.get("gate_results", {}).get(stage_name)
        if not result:
            return "needs_user"
        if result["status"] in {"PASS", "NEEDS_USER"}:
            return "pass"
        return result.get("return_to") or "fail_stop"

    return route
