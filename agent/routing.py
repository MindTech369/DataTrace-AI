
from agent.state import AgentState


def validation_router(state: AgentState) -> str:
    if state.get("validation_status") == "valid":
        return "valid"

    return "invalid"





def evidence_router(state: AgentState) -> str:
    status = state.get("evidence_status")

    if status == "more_checks_needed":
        return "more_checks_needed"

    if status == "sufficient":
        return "sufficient"

    if status == "insufficient":
        return "insufficient"

    raise ValueError(
        f"Invalid evidence_status: {status}"
    )