
from agent.state import AgentState
from pathlib import Path
from rag.retrieval import KnowledgeRetriever
from agent.intent import understand_request
from agent.planning import plan_investigation, run_checks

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
        "kpi": state.get("identified_kpi") or intent.get("kpi"),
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
    Verify whether the investigation results provide sufficient evidence.
    """

    # Evidence verification logic will be added later.
    return {
        "evidence_status": ""
    }





def final_response_node(state: AgentState) -> dict:
    """
    Generate the final investigation report for the user.
    """

    # LLM integration and response generation will be added later.
    return {
        "final_response": ""
    }




def request_clarification_node(state: AgentState) -> dict:
    """Generate a message asking the user to provide missing information."""

    missing_fields = state.get("validation_errors", [])

    message = (
        f"The following required information is missing: "
        f"{', '.join(missing_fields)}. "
        "Please provide the missing information so the investigation can continue."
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
    
    
    