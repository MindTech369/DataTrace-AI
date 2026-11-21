"""Investigation Planning and Tool Calling."""

import json

from langchain_core.messages import SystemMessage, HumanMessage

from agent.llm import get_llm
from agent.prompts import SYSTEM_PROMPT, PLANNING_PROMPT
from agent.tool_registry import TOOLS, TOOLS_BY_NAME


def plan_investigation(intent: dict) -> list[dict]:
    """Ask the model which checks to run. Returns a list of tool calls."""
    llm = get_llm().bind_tools(TOOLS)
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=PLANNING_PROMPT.format(intent=json.dumps(intent, indent=2))),
    ])
    return response.tool_calls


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