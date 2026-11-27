
from agent.state import AgentState

MAX_ATTEMPTS = 3 

def validation_router(state: AgentState) -> str:
    if state.get("validation_status") == "valid":
        return "valid"

    return "invalid"


def missing_info_router(state: AgentState) -> str:
    missing_info = state.get("missing_info", [])

    if missing_info:
        return "needs_clarification"

    return "ready"


def evidence_router(state: AgentState) -> str:
    status = state.get("evidence_status")
    attempts = state.get("investigation_attempts", 0)

    if status == "more_checks_needed":
        if not state.get("investigation_plan"):
            return "no_more_checks"

        if attempts < MAX_ATTEMPTS:
            return "more_checks_needed"

        return "max_attempts_reached"

    if status == "sufficient":
        return "sufficient"

    if status == "insufficient":
        return "insufficient"

    raise ValueError(
        f"Invalid evidence_status: {status}"
    )