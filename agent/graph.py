import traceback
from langgraph.graph import StateGraph, START, END

from agent.state import AgentState

from agent.nodes import (
    start_execution_node,
    workflow_completion_node,
    input_validation_node,
    request_clarification_node,
    rag_retrieval_node,
    problem_analysis_node,
    investigation_planning_node,
    tool_execution_node,
    evidence_verification_node,
    final_response_node,
)

from agent.routing import (
    validation_router,
    evidence_router,
    missing_info_router,
)

builder = StateGraph(AgentState)
builder.add_node("start_execution", start_execution_node)
builder.add_node("input_validation", input_validation_node)
builder.add_node("request_clarification", request_clarification_node)
builder.add_node("rag_retrieval", rag_retrieval_node)
builder.add_node("problem_analysis", problem_analysis_node)
builder.add_node("investigation_planning", investigation_planning_node)
builder.add_node("tool_execution", tool_execution_node)
builder.add_node("evidence_verification", evidence_verification_node)
builder.add_node("final_response", final_response_node)
builder.add_node("workflow_completion", workflow_completion_node)
builder.add_edge(START, "start_execution")
builder.add_edge("start_execution", "input_validation")

builder.add_conditional_edges(
    "input_validation",
    validation_router,
    {
        "valid": "problem_analysis", "invalid": "request_clarification"
    },
)
builder.add_edge("request_clarification", "workflow_completion")
builder.add_edge("rag_retrieval", "investigation_planning")
builder.add_edge("investigation_planning", "tool_execution")
builder.add_edge("tool_execution", "evidence_verification")

builder.add_conditional_edges(
    "evidence_verification",
    evidence_router,
    {
        "more_checks_needed": "investigation_planning",
        "no_more_checks": "final_response",
        "sufficient": "final_response",
        "insufficient": "final_response",
        "max_attempts_reached": "final_response",
    },
)
builder.add_conditional_edges(
    "problem_analysis",
    missing_info_router,
    {
        "needs_clarification": "request_clarification",
        "ready": "rag_retrieval",
    },
)
builder.add_edge("final_response", "workflow_completion")
builder.add_edge("workflow_completion", END)
graph = builder.compile()



def run_agent(initial_state: AgentState) -> dict:
    """Run the agent and handle unexpected workflow errors."""

    try:
        return graph.invoke(initial_state)

    except Exception as error:
        traceback.print_exc()

        return {
            **initial_state,
            "execution_status": "failed",
            "execution_errors": [
                f"{type(error).__name__}: {error}"
            ]
        }
