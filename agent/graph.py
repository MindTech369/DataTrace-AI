from langgraph.graph import StateGraph, START, END

from agent.state import AgentState

from agent.nodes import (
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
)

builder = StateGraph(AgentState)
builder.add_node("input_validation", input_validation_node)
builder.add_node("request_clarification", request_clarification_node)
builder.add_node("rag_retrieval", rag_retrieval_node)
builder.add_node("problem_analysis", problem_analysis_node)
builder.add_node("investigation_planning", investigation_planning_node)
builder.add_node("tool_execution", tool_execution_node)
builder.add_node("evidence_verification", evidence_verification_node)
builder.add_node("final_response", final_response_node)

builder.add_edge(START, "input_validation")

builder.add_conditional_edges(
    "input_validation",
    validation_router,
    {
        "valid": "rag_retrieval",
        "invalid": "request_clarification",
    },
)
builder.add_edge("request_clarification", END)
builder.add_edge("rag_retrieval", "problem_analysis")
builder.add_edge("problem_analysis", "investigation_planning")
builder.add_edge("investigation_planning", "tool_execution")
builder.add_edge("tool_execution", "evidence_verification")
builder.add_conditional_edges(
    "evidence_verification",
    evidence_router,
    {
        "more_checks_needed": "investigation_planning",
        "sufficient": "final_response",
        "insufficient": "final_response",
    },
)
builder.add_edge("final_response", END)
graph = builder.compile()