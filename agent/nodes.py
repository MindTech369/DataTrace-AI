
from agent.state import AgentState
from agent.llm import get_llm
from pathlib import Path
from rag.retrieval import KnowledgeRetriever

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
    Understand the business problem and identify the relevant KPI.
    """

    llm = get_llm()

    prompt = f"""
    You are an AI data analyst.

    Analyze the following discrepancy:

    User problem: {state.get("user_problem", "")}
    Report A: {state.get("report_a", "")}
    Report B: {state.get("report_b", "")}
    Data source: {state.get("data_source", "")}

    Identify the main KPI related to this problem.

    Return only the KPI name.
    If the KPI cannot be identified, return "Unknown".
    """

    response = llm.invoke(prompt)
    identified_kpi = response.content.strip()

    return {
        "identified_kpi": identified_kpi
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
    
    
    
    
def start_execution_node(state: AgentState) -> dict:
    """Mark the agent workflow as running."""
    return {
        "execution_status": "running",
        "execution_errors": []
    }
    
    
    
def workflow_completion_node(state: AgentState) -> dict:
    """Mark the current workflow execution as completed."""
    return {
        "execution_status": "completed"
    }  
    
    
    
    
def workflow_error_node(state: AgentState) -> dict:
    """Mark workflow execution as failed."""
    return {
        "execution_status": "failed"
    }