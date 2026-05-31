from __future__ import annotations

import sqlite3
from functools import partial
from pathlib import Path
from typing import Any

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .config import AgentConfig
from .llm import LLMClient
from .skill_loader import SkillLoader
from .state import StoryState
from .nodes.analyst import branch_analysis
from .nodes.load_story import load_story
from .nodes.outline_writer import write_outline
from .nodes.quality_gate import make_quality_gate, route_gate
from .nodes.script_doctor import run_script_doctor
from .nodes.script_writer import write_batch_script, write_trial_script
from .nodes.type_detector import detect_type
from .nodes.write_outputs import fail_stop, write_outputs


CONFIRMATION_STAGES = {
    "type": "类型检测",
    "analysis": "分支分析",
    "outline": "分集大纲",
    "trial": "试写",
    "doctor": "Script Doctor",
}


def build_graph(config: AgentConfig):
    config.checkpoint_db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.checkpoint_db, check_same_thread=False)
    checkpointer = SqliteSaver(conn)
    if hasattr(checkpointer, "setup"):
        checkpointer.setup()

    skill_loader = SkillLoader(config.skill_root)
    llm = LLMClient(config.model)

    builder = StateGraph(StoryState)
    builder.add_node("load_story", load_story)
    builder.add_node("type_detector", partial(detect_type, skill_loader=skill_loader, llm=llm))
    builder.add_node("type_quality_gate", partial(make_quality_gate("type"), skill_loader=skill_loader, llm=llm))
    builder.add_node("confirm_type", make_confirmation_node("type"))
    builder.add_node("branch_analysis", partial(branch_analysis, skill_loader=skill_loader, llm=llm))
    builder.add_node("analysis_quality_gate", partial(make_quality_gate("analysis"), skill_loader=skill_loader, llm=llm))
    builder.add_node("confirm_analysis", make_confirmation_node("analysis"))
    builder.add_node("outline_writer", partial(write_outline, skill_loader=skill_loader, llm=llm))
    builder.add_node("outline_quality_gate", partial(make_quality_gate("outline"), skill_loader=skill_loader, llm=llm))
    builder.add_node("confirm_outline", make_confirmation_node("outline"))
    builder.add_node("trial_script_writer", partial(write_trial_script, skill_loader=skill_loader, llm=llm))
    builder.add_node("trial_quality_gate", partial(make_quality_gate("trial"), skill_loader=skill_loader, llm=llm))
    builder.add_node("confirm_trial", make_confirmation_node("trial"))
    builder.add_node("batch_script_writer", partial(write_batch_script, skill_loader=skill_loader, llm=llm))
    builder.add_node("script_doctor", partial(run_script_doctor, skill_loader=skill_loader, llm=llm))
    builder.add_node("doctor_quality_gate", partial(make_quality_gate("doctor"), skill_loader=skill_loader, llm=llm))
    builder.add_node("confirm_doctor", make_confirmation_node("doctor"))
    builder.add_node("final_quality_gate", partial(make_quality_gate("final"), skill_loader=skill_loader, llm=llm))
    builder.add_node("write_outputs", partial(write_outputs, skill_loader=skill_loader))
    builder.add_node("fail_stop", fail_stop)

    builder.add_edge(START, "load_story")
    builder.add_edge("load_story", "type_detector")
    builder.add_edge("type_detector", "type_quality_gate")
    builder.add_conditional_edges(
        "type_quality_gate",
        route_gate("type"),
        {"pass": "confirm_type", "type_detector": "type_detector", "needs_user": "confirm_type", "fail_stop": "fail_stop"},
    )
    builder.add_conditional_edges(
        "confirm_type",
        route_confirmation("type"),
        {"approved": "branch_analysis", "rejected": "fail_stop"},
    )
    builder.add_edge("branch_analysis", "analysis_quality_gate")
    builder.add_conditional_edges(
        "analysis_quality_gate",
        route_gate("analysis"),
        {"pass": "confirm_analysis", "branch_analysis": "branch_analysis", "needs_user": "confirm_analysis", "fail_stop": "fail_stop"},
    )
    builder.add_conditional_edges(
        "confirm_analysis",
        route_confirmation("analysis"),
        {"approved": "outline_writer", "rejected": "fail_stop"},
    )
    builder.add_edge("outline_writer", "outline_quality_gate")
    builder.add_conditional_edges(
        "outline_quality_gate",
        route_gate("outline"),
        {"pass": "confirm_outline", "outline_writer": "outline_writer", "branch_analysis": "branch_analysis", "needs_user": "confirm_outline", "fail_stop": "fail_stop"},
    )
    builder.add_conditional_edges(
        "confirm_outline",
        route_confirmation("outline"),
        {"approved": "trial_script_writer", "rejected": "fail_stop"},
    )
    builder.add_edge("trial_script_writer", "trial_quality_gate")
    builder.add_conditional_edges(
        "trial_quality_gate",
        route_gate("trial"),
        {"pass": "confirm_trial", "trial_script_writer": "trial_script_writer", "outline_writer": "outline_writer", "needs_user": "confirm_trial", "fail_stop": "fail_stop"},
    )
    builder.add_conditional_edges(
        "confirm_trial",
        route_confirmation("trial"),
        {"approved": "batch_script_writer", "rejected": "fail_stop"},
    )
    builder.add_edge("batch_script_writer", "script_doctor")
    builder.add_edge("script_doctor", "doctor_quality_gate")
    builder.add_conditional_edges(
        "doctor_quality_gate",
        route_gate("doctor"),
        {"pass": "confirm_doctor", "script_doctor": "script_doctor", "trial_script_writer": "trial_script_writer", "outline_writer": "outline_writer", "needs_user": "confirm_doctor", "fail_stop": "fail_stop"},
    )
    builder.add_conditional_edges(
        "confirm_doctor",
        route_confirmation("doctor"),
        {"approved": "final_quality_gate", "rejected": "fail_stop"},
    )
    builder.add_conditional_edges(
        "final_quality_gate",
        route_gate("final"),
        {"pass": "write_outputs", "script_doctor": "script_doctor", "branch_analysis": "branch_analysis", "needs_user": "fail_stop", "fail_stop": "fail_stop"},
    )
    builder.add_edge("write_outputs", END)
    builder.add_edge("fail_stop", END)

    return builder.compile(checkpointer=checkpointer)


def make_confirmation_node(stage_name: str):
    def confirm(state: StoryState) -> dict[str, Any]:
        label = CONFIRMATION_STAGES[stage_name]
        payload = {
            "stage": stage_name,
            "label": label,
            "question": f"请确认{label}产物是否可以进入下一阶段。",
            "artifact_keys": list(state.get("artifacts", {}).keys()),
            "gate_result": state.get("gate_results", {}).get(stage_name),
            "output_dir": state["output_dir"],
        }
        decision = interrupt(payload)
        approved, notes = normalize_decision(decision)
        confirmations = dict(state.get("confirmations", {}))
        confirmations[stage_name] = {"approved": approved, "notes": notes}
        return {"confirmations": confirmations, "stage": f"confirm_{stage_name}"}

    return confirm


def normalize_decision(decision: Any) -> tuple[bool, str]:
    if isinstance(decision, dict):
        return bool(decision.get("approved")), str(decision.get("notes") or "")
    return bool(decision), ""


def route_confirmation(stage_name: str):
    def route(state: StoryState) -> str:
        confirmation = state.get("confirmations", {}).get(stage_name, {})
        return "approved" if confirmation.get("approved") else "rejected"

    return route


def runtime_config(thread_id: str) -> dict[str, dict[str, str]]:
    return {"configurable": {"thread_id": thread_id}}


def output_dir_for(config: AgentConfig, title: str) -> Path:
    from .io_utils import ensure_output_dir

    return ensure_output_dir(config.output_root, title)
