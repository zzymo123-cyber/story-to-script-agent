from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from langgraph.types import Command

from .config import load_config
from .graph import build_graph, output_dir_for, runtime_config
from .state import initial_state


def main() -> None:
    # Ensure UTF-8 output on Windows GBK terminals
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="story-to-script-agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    start = subparsers.add_parser("start", help="Start a story conversion thread.")
    start.add_argument("--story", required=True, help="Path to the story markdown/text file.")
    start.add_argument("--title", required=True, help="Story title and default thread id.")
    start.add_argument("--thread-id", help="Override thread id. Defaults to --title.")

    resume = subparsers.add_parser("resume", help="Resume a paused thread.")
    resume.add_argument("--thread-id", required=True)
    decision = resume.add_mutually_exclusive_group(required=True)
    decision.add_argument("--approve", action="store_true")
    decision.add_argument("--reject", action="store_true")
    resume.add_argument("--notes", default="")

    status = subparsers.add_parser("status", help="Inspect persisted graph state.")
    status.add_argument("--thread-id", required=True)

    args = parser.parse_args()
    if args.command == "start":
        run_start(args)
    elif args.command == "resume":
        run_resume(args)
    elif args.command == "status":
        run_status(args)


def run_start(args: argparse.Namespace) -> None:
    config = load_config()
    graph = build_graph(config)
    story_path = Path(args.story).expanduser()
    if not story_path.is_absolute():
        story_path = Path.cwd() / story_path
    output_dir = output_dir_for(config, args.title)
    state = initial_state(str(story_path), args.title, str(output_dir))
    result = graph.invoke(state, config=runtime_config(args.thread_id or args.title))
    print_result(result)


def run_resume(args: argparse.Namespace) -> None:
    config = load_config()
    graph = build_graph(config)
    payload = {"approved": args.approve, "notes": args.notes}
    result = graph.invoke(Command(resume=payload), config=runtime_config(args.thread_id))
    print_result(result)


def run_status(args: argparse.Namespace) -> None:
    config = load_config()
    graph = build_graph(config)
    snapshot = graph.get_state(runtime_config(args.thread_id))
    values = snapshot.values if snapshot else {}
    printable = {
        "thread_id": args.thread_id,
        "next": list(snapshot.next) if snapshot else [],
        "stage": values.get("stage"),
        "status": values.get("status"),
        "output_dir": values.get("output_dir"),
        "genre": values.get("genre"),
        "confirmations": values.get("confirmations"),
        "gate_results": values.get("gate_results"),
        "failure_reason": values.get("failure_reason"),
    }
    print(json.dumps(printable, ensure_ascii=False, indent=2, default=str))


def print_result(result: Any) -> None:
    if isinstance(result, dict) and "__interrupt__" in result:
        interrupts = result["__interrupt__"]
        payloads = [getattr(item, "value", item) for item in interrupts]
        print("Graph paused for user confirmation:")
        print(json.dumps(payloads, ensure_ascii=False, indent=2, default=str))
        return
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
