
from agent.state import AgentState
from pathlib import Path
from rag.retrieval import KnowledgeRetriever
from agent.intent import understand_request
from agent.planning import plan_investigation, run_checks
from agent.response import write_response

def input_validation_node(state: AgentState) -> dict:

    required_fields = [
        "user_problem",
        "report_a",
        "report_b",
        "data_source"
    ]

    missing_fields = []

    for field in required_fields:
        if not state.get(field):
            missing_fields.append(field)

    if missing_fields:
        return {
            "validation_status": "invalid",
            "validation_errors": missing_fields
        }

    return {
        "validation_status": "valid",
        "validation_errors": []
    }




def rag_retrieval_node(state: AgentState) -> dict:
    """
    Retrieve relevant business knowledge using the RAG system.
    """

    retriever = KnowledgeRetriever(
        Path(__file__).resolve().parent.parent / "rag" / "knowledge_base"
    )

    question = state.get("user_problem", "")
    kpi = state.get("identified_kpi", "")

    search_query = f"{question} {kpi}"

    references = retriever.retrieve(
        search_query,
        top_k=2
    )

    rag_context = "\n\n".join(
        f"[{item['chunk_id']}]\n{item['text']}"
        for item in references
    )

    return {
        "rag_context": rag_context
    }





def problem_analysis_node(state: AgentState) -> dict:
    """
    Understand the user's request and identify the KPI and report settings.
    """
    message = (
        f"{state.get('user_problem', '')}\n"
        f"Report A: {state.get('report_a', '')}\n"
        f"Report B: {state.get('report_b', '')}\n"
        f"Data source: {state.get('data_source', '')}"
    )

    result = understand_request(message)

    return {
        "identified_kpi": result.kpi or "Unknown",
        "report_settings": result.model_dump(),
        "missing_info": result.missing_info,
    }





def investigation_planning_node(state: AgentState) -> dict:
    """
    Plan the investigation and select the required analysis tools.
    """

    intent = state.get("report_settings", {}) or {}

    intent = {
        **intent,
        "kpi": (
    state.get("identified_kpi")
    if state.get("identified_kpi") != "Unknown"
    else None
),
        "previous_tool_results": state.get("tool_results", [])
    }

    tool_calls = plan_investigation(intent)

    return {
        "investigation_plan": tool_calls,
        "selected_tools": [
            call["name"] for call in tool_calls
        ],
        "investigation_attempts": state.get("investigation_attempts", 0) + 1
    }





def tool_execution_node(state: AgentState) -> dict:
    """
    Execute selected tools and preserve previous investigation results.
    """

    tool_calls = state.get("investigation_plan", [])

    new_results = run_checks(tool_calls)

    previous_results = state.get("tool_results", [])

    all_results = previous_results + new_results

    new_errors = [
        f"{item['tool']}: {item['error']}"
        for item in new_results
        if "error" in item
    ]

    previous_errors = state.get("execution_errors", [])

    return {
        "tool_results": all_results,
        "execution_errors": previous_errors + new_errors
    }




def evidence_verification_node(state: AgentState) -> dict:
    """
    Verify evidence and generate the investigation report.
    """

    result = write_response(
        intent=state.get("report_settings", {}),
        rag_context=state.get("rag_context", ""),
        tool_results=state.get("tool_results", []),
    )

    return {
        "evidence_status": result.evidence_status,
        "most_likely_cause": result.most_likely_cause,
        "rules_used": result.rules_used,
        "final_response": result.final_response,
    }





def final_response_node(state: AgentState) -> dict:
    stop_reason = None

    if (
        state.get("evidence_status") == "more_checks_needed"
        and state.get("investigation_attempts", 0) >= 3
    ):
        stop_reason = "max_attempts_reached"

    return {
        "investigation_stop_reason": stop_reason,
        "final_response": state.get("final_response", "")
    }





def request_clarification_node(state: AgentState) -> dict:
    """Generate a clear message asking the user for missing information."""

    missing_fields = state.get("validation_errors", [])

    field_names = {
        "user_problem": "Description of the problem",
        "report_a": "Report A",
        "report_b": "Report B",
        "data_source": "Data source"
    }

    missing_details = [
        f"- {field_names.get(field, field)}"
        for field in missing_fields
    ]

    message = (
        "Your request is missing some required information.\n\n"
        "Please provide the following details:\n"
        + "\n".join(missing_details)
        + "\n\nOnce you provide the missing information, "
        "you can submit your request again."
    )

    return {
        "clarification_message": message
    }

    
    
    
    
def start_execution_node(state: AgentState) -> dict:
    """Mark the agent workflow as running."""
    return {
        "execution_status": "running",
        "execution_errors": [],
        "investigation_attempts": 0
    }
    
    
    
def workflow_completion_node(state: AgentState) -> dict:

    execution_errors = state.get("execution_errors", [])

    if execution_errors:
        return {
            "execution_status": "completed_with_errors"
        }

    return {
        "execution_status": "completed"
    }
    
    
