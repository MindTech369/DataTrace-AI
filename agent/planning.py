"""Investigation Planning and Tool Calling."""
from __future__ import annotations
import json

from langchain_core.messages import SystemMessage, HumanMessage

from agent.llm import get_llm
from agent.prompts import SYSTEM_PROMPT, PLANNING_PROMPT
from agent.tool_registry import TOOLS, TOOLS_BY_NAME
def _call_key(name, args) -> tuple:
    return name, json.dumps(args or {}, sort_keys=True, default=str)


def drop_repeated_checks(tool_calls: list[dict], previous_results: list[dict] | None) -> list[dict]:
    """Code rule: never run a check again with the same arguments."""
    seen = {_call_key(r.get("tool"), r.get("args")) for r in (previous_results or [])}
    kept = []
    for call in tool_calls:
        key = _call_key(call["name"], call["args"])
        if key not in seen:
            kept.append(call)
            seen.add(key)
    return kept

def plan_investigation(intent: dict, previous_tool_results: list[dict] | None = None) -> list[dict]:
    """Ask the model which checks to run. Returns a list of tool calls."""
    intent = dict(intent)
    previous = previous_tool_results or intent.pop("previous_tool_results", None)
    intent.pop("previous_tool_results", None)

    # Code rule: with a required setting missing, no tool runs; the agent asks the user instead.
    if intent.get("missing_info"):
        return []

    message = PLANNING_PROMPT.format(intent=json.dumps(intent, indent=2))
    if previous:
        short = []
        for item in previous:
            item = dict(item)
            if isinstance(item.get("result"), dict):
                item["result"] = {k: v for k, v in item["result"].items() if k != "references"}
            short.append(item)
        message += "\nprevious_tool_results:\n" + json.dumps(short, indent=2)

    llm = get_llm().bind_tools(TOOLS)
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=message),
    ])
    return drop_repeated_checks(response.tool_calls, previous)


def run_checks(tool_calls: list[dict]) -> list[dict]:
    """Run the tool calls chosen by the model and collect the results."""
    results = []
    for call in tool_calls:
        tool = TOOLS_BY_NAME.get(call["name"])
        if tool is None:
            results.append({"tool": call["name"], "args": call["args"], "error": "Unknown tool"})
            continue
        try:
            output = tool.invoke(call["args"])
            results.append({"tool": call["name"], "args": call["args"], "result": output})
        except Exception as error:
            results.append({"tool": call["name"], "args": call["args"], "error": str(error)})
    return results