
from typing import TypedDict, Optional

class AgentState(TypedDict, total=False):
    # User Inputs
    user_problem: str
    report_a: str
    report_b: str
    data_source: str

    # Input Validation
    validation_status: str
    validation_errors: list[str]

    # RAG Retrieval
    rag_context: str

    # Problem Understanding & KPI Identification
    identified_kpi: str
    report_settings: dict
    missing_info: list[str]

    # Investigation Planning
    investigation_plan: list[dict]
    selected_tools: list[str]
    investigation_attempts: int
    investigation_stop_reason: Optional[str]

    # Tool Execution
    tool_results: list[dict]

    # Evidence Verification
    evidence_status: str
    most_likely_cause: Optional[str]
    rules_used: list[str]


    # Final Response
    final_response: str
    evidence_evaluation: dict
    report_validation: dict
    report_source: str
    
    # Message sent to the user when required input is missing
    clarification_message: str
    
    # Workflow Execution Management
    execution_status: str
    execution_errors: list[str]