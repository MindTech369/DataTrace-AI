
from agent.state import AgentState
from pathlib import Path
from rag.rag_answer import load_retriever
from agent.intent import understand_request
from agent.planning import plan_investigation, run_checks
from agent.response import evaluate_evidence, write_checked_response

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
    Retrieve relevant business knowledge using the updated RAG system.
    """

    knowledge_dir = Path(__file__).resolve().parent.parent / "rag" / "knowledge_base"

    retriever = load_retriever(knowledge_dir)

    question = state.get("user_problem", "")
    kpi = state.get("identified_kpi", "")

    search_query = f"{question} {kpi}"

    references = retriever.retrieve(
        search_query,
        top_k=3,
        include_test_data=False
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
    }

    tool_calls = plan_investigation(
        intent,
        previous_tool_results=state.get("tool_results", [])
    )

    return {
        "investigation_plan": tool_calls,
        "selected_tools": [
            call["name"] for call in tool_calls
        ]
    }





def tool_execution_node(state: AgentState) -> dict:
    """
    Execute selected tools and preserve previous results and errors.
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
        "execution_errors": previous_errors + new_errors,
        "investigation_attempts": (
            state.get("investigation_attempts", 0) + 1
            if tool_calls
            else state.get("investigation_attempts", 0)
        ),
    }





def evidence_verification_node(state: AgentState) -> dict:
    """
    Evaluate whether the collected evidence is sufficient
    to explain the KPI discrepancy.
    """

    evaluation = evaluate_evidence(
        intent=state.get("report_settings", {}),
        rag_context=state.get("rag_context", ""),
        tool_results=state.get("tool_results", []),
    )

    return {
        "evidence_status": evaluation.evidence_status,
        "most_likely_cause": evaluation.most_likely_cause,
        "rules_used": evaluation.rules_used,
        "evidence_evaluation": evaluation.model_dump(),
    }







def final_response_node(state: AgentState) -> dict:
    """
    Generate the final report and validate it against computed evidence.
    """

    status = state.get("evidence_status")
    attempts = state.get("investigation_attempts", 0)

    if status == "more_checks_needed":
        if not state.get("investigation_plan"):
            stop_reason = "no_more_checks"
        elif attempts >= 3:
            stop_reason = "max_attempts_reached"
        else:
            stop_reason = "completed"

    elif status == "sufficient":
        stop_reason = "sufficient"

    else:
        stop_reason = "insufficient"

    result = write_checked_response(
        intent=state.get("report_settings", {}),
        rag_context=state.get("rag_context", ""),
        tool_results=state.get("tool_results", []),
        evaluation=state.get("evidence_evaluation", {}),
        stop_reason=stop_reason,
    )

    return {
        "final_response": result["report"],
        "report_validation": result["validation"],
        "report_source": result["source"],
        "investigation_stop_reason": stop_reason,
    }






def request_clarification_node(state: AgentState) -> dict:
    missing_info = state.get("missing_info", [])
    validation_errors = state.get("validation_errors", [])

    clarification_labels = {
        "user_problem": "Problem description",
        "report_a": "Report A details",
        "report_b": "Report B details",
        "data_source": "Data source",
        "same_database_state": "Whether both reports use the same database snapshot",
        "source_table": "Source table",

        "start_date": "Start date",
        "end_date_exclusive": "Exclusive end date",
        "status": "Order status",
        "counting_method": "Counting method",

        "report_a.status": "Report A status filter",
        "report_b.status": "Report B status filter",

        "report_a.start_date": "Report A start date",
        "report_b.start_date": "Report B start date",

        "report_a.end_date_exclusive": "Report A end date (exclusive)",
        "report_b.end_date_exclusive": "Report B end date (exclusive)",
    }

    questions = []

    for item in missing_info:
        key = item.split(" (", 1)[0]
        label = clarification_labels.get(
            key,
            key.replace("_", " ").replace(".", " ")
        )
        questions.append(label)

    messages = []

    if questions:
        messages.append(
            "Please provide the following missing information:\n"
            + "\n".join(f"- {question}" for question in questions)
        )

    if validation_errors:
        messages.append(
            "Validation issues:\n"
            + "\n".join(f"- {error}" for error in validation_errors)
        )

    return {
        "clarification_message": "\n\n".join(messages)
    }


    
    
    
    

def start_execution_node(state: AgentState) -> dict:
    """Initialize a clean agent workflow execution."""

    return {
        # Execution status
        "execution_status": "running",
        "execution_errors": [],

        # Input validation
        "validation_status": None,
        "validation_errors": [],

        # RAG and analysis
        "rag_context": "",
        "identified_kpi": None,
        "report_settings": {},
        "missing_info": [],

        # Investigation
        "investigation_attempts": 0,
        "investigation_plan": [],
        "selected_tools": [],
        "tool_results": [],
        "investigation_stop_reason": None,

        # Evidence evaluation
        "evidence_status": None,
        "most_likely_cause": None,
        "rules_used": [],
        "evidence_evaluation": None,

        # Final response
        "final_response": None,
        "report_validation": None,
        "report_source": None,
        "clarification_message": None,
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
    
    
