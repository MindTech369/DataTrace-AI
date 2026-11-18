
from agent.state import AgentState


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

    # RAG integration will be added later.
    rag_context = ""

    return {
        "rag_context": rag_context
    }




def problem_analysis_node(state: AgentState) -> dict:
    """
    Understand the business problem and identify the relevant KPI.
    """

    # LLM integration will be added later.
    return {
        "identified_kpi": ""
    }





def investigation_planning_node(state: AgentState) -> dict:
    """
    Plan the investigation and select the required analysis tools.
    """

    # LLM integration and tool selection will be added later.
    return {
        "investigation_plan": [],
        "selected_tools": []
    }





def tool_execution_node(state: AgentState) -> dict:
    """
    Execute the selected data analysis tools.
    """

    # Tool integration will be added later.
    return {
        "tool_results": []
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