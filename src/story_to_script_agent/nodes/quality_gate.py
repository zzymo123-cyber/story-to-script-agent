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
        retry_counts = dict(state.get("retry_counts") or {})
        if result["status"] == "FAIL":
            retry_counts[stage_name] = retry_counts.get(stage_name, 0) + 1
        next_state = dict(state)
        next_state["gate_results"] = gate_results
        next_state["retry_counts"] = retry_counts
        next_state["stage"] = f"{stage_name}_quality_gate"
        if result["status"] == "FAIL" and not result["return_to"]:
            result["return_to"] = RETURN_TO_BY_STAGE.get(stage_name)
        write_gate_report(next_state, stage_name, result)
        write_state_snapshot(next_state)
        return {
            "gate_results": gate_results,
            "retry_counts": retry_counts,
            "stage": f"{stage_name}_quality_gate",
        }

    return quality_gate


VALID_RETURN_NODES = {
    "type_detector",
    "branch_analysis",
    "outline_writer",
    "trial_script_writer",
    "script_doctor",
    "fail_stop",
}


def _normalize_return_to(raw_value: str | None, stage_name: str) -> str | None:
    """Normalize LLM-returned return_to into a valid graph node name."""
    if not raw_value or not isinstance(raw_value, str):
        return RETURN_TO_BY_STAGE.get(stage_name)
    # Strip path components and file extension, replace hyphens
    name = raw_value.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    name = name.removesuffix(".md").replace("-", "_")
    if name in VALID_RETURN_NODES:
        return name
    return RETURN_TO_BY_STAGE.get(stage_name)


def _strip_code_fence(text: str) -> str:
    """Remove markdown code fences wrapping JSON."""
    stripped = text.strip()
    # Remove ```json ... ``` or ``` ... ```
    stripped = re.sub(r"^```(?:json)?\s*", "", stripped)
    stripped = re.sub(r"\s*```$", "", stripped)
    return stripped.strip()


def _repair_truncated_json(text: str) -> str:
    """Best-effort repair of a truncated JSON object by closing open brackets."""
    # Count unclosed braces and brackets
    depth_brace = 0
    depth_bracket = 0
    in_string = False
    escape_next = False
    for ch in text:
        if escape_next:
            escape_next = False
            continue
        if ch == "\\" and in_string:
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == "{":
            depth_brace += 1
        elif ch == "}":
            depth_brace -= 1
        elif ch == "[":
            depth_bracket += 1
        elif ch == "]":
            depth_bracket -= 1
    # Close any open string, brackets, and braces
    suffix = ""
    if in_string:
        suffix += '"'
    suffix += "]" * max(depth_bracket, 0)
    suffix += "}" * max(depth_brace, 0)
    return text + suffix


def parse_gate_result(raw: str, stage_name: str) -> GateResult:
    # Strip markdown code fences first
    cleaned = _strip_code_fence(raw)
    match = re.search(r"\{.*\}", cleaned, flags=re.S)
    if not match:
        # Fall back to original raw in case stripping removed too much
        match = re.search(r"\{.*\}", raw, flags=re.S)
    if not match:
        return {
            "status": "NEEDS_USER",
            "stage": stage_name,
            "issues": ["质量门没有返回可解析 JSON。", raw[:500]],
            "return_to": None,
            "summary": "需要人工检查质量门输出。",
        }
    json_candidate = match.group(0)
    try:
        data = json.loads(json_candidate)
    except json.JSONDecodeError:
        # Try repairing truncated JSON
        repaired = _repair_truncated_json(json_candidate)
        try:
            data = json.loads(repaired)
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
    return_to = _normalize_return_to(data.get("return_to"), stage_name)
    return {
        "status": status,
        "stage": str(data.get("stage") or stage_name),
        "issues": [str(issue) for issue in issues],
        "return_to": return_to,
        "summary": str(data.get("summary") or ""),
    }


def route_gate(stage_name: str):
    MAX_RETRIES = 3

    def route(state: StoryState) -> str:
        result = state.get("gate_results", {}).get(stage_name)
        if not result:
            return "needs_user"
        if result["status"] in {"PASS", "NEEDS_USER"}:
            return "pass"
        # FAIL path: enforce retry limit
        retries = (state.get("retry_counts") or {}).get(stage_name, 0)
        if retries >= MAX_RETRIES:
            return "needs_user"
        return result.get("return_to") or "fail_stop"

    return route
