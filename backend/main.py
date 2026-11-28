"""DataTrace AI HTTP integration. Run from repository root: python -m uvicorn backend.main:app."""
import logging
import os
import sqlite3
import re
from threading import Event
from contextlib import closing
from pathlib import Path
from typing import Literal, Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / 'data' / 'datatrace.db'
load_dotenv(ROOT / '.env')
log = logging.getLogger(__name__)
_agent_verified = Event()
app = FastAPI(title='DataTrace AI', version='1.2.2', description='Local investigation API. Agent uses Gemini; evidence endpoint uses read-only SQLite and RAG.')
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:3000','http://127.0.0.1:3000','http://localhost:5173','http://127.0.0.1:5173'], allow_methods=['GET','POST'], allow_headers=['Content-Type'])

class AgentRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    user_problem: str = Field(min_length=1, max_length=4000)
    report_a: str = Field(min_length=1, max_length=4000)
    report_b: str = Field(min_length=1, max_length=4000)
    data_source: str = Field(min_length=1, max_length=1000)

class Report(BaseModel):
    model_config = ConfigDict(extra='forbid')
    start_date: str | None = None
    end_date_exclusive: str | None = None
    status: str | None = None
    counting_method: Literal['COUNT(*)','COUNT(DISTINCT order_id)'] | None = None

class Counts(BaseModel):
    model_config = ConfigDict(extra='forbid')
    report_a: StrictInt = Field(ge=0)
    report_b: StrictInt = Field(ge=0)

class EvidenceRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=4000)
    source_table: Literal['orders'] | None = None
    date_field: Literal['order_purchase_timestamp'] | None = None
    same_database_state: StrictBool | None = None
    report_a: Report | None = None
    report_b: Report | None = None
    reported_counts: Counts | None = None

# Public tool payloads are limited to the fields in the existing tool contract.
TOOLS = {'verify_discrepancy', 'check_status_filter', 'check_date_range', 'check_duplicates', 'retrieve_rules'}
CAUSES = {'status_filter','date_range','duplicate_rows','status_then_date','matching_settings'}
STATUSES = {'all','delivered','shipped','canceled','unavailable','processing','invoiced','created','approved'}
NUMBERS = {'report_a_count','report_b_count','difference','only_in_a','only_in_b','extra_duplicate_rows','repeated_order_id_count','delivered_order_kpi','intermediate_delivered_count','status_contribution','date_contribution','overlap_count','excluded_union_count','all_orders','filtered_orders','total_rows','unique_orders'}
DATES = {'start','end_exclusive','start_date','end_date','start_a','end_a','start_b','end_b','a_start_date','a_end_date_exclusive','b_start_date','b_end_date_exclusive'}
REF_ID = re.compile(r'(?:kpi_definition|investigation_rules|data_dictionary)\.md::section_[0-9]+')

def reference_ids(value):
    return [v for v in value if isinstance(v,str) and REF_ID.fullmatch(v)] if isinstance(value,list) else []

def public_refs(value):
    return [{'chunk_id': r['chunk_id'], 'text': r['text']} for r in value
            if isinstance(r,dict) and reference_ids([r.get('chunk_id')]) and isinstance(r.get('text'),str)] if isinstance(value,list) else []

def public_fields(value):
    if not isinstance(value,dict):
        return {}
    result = {}
    for k,v in value.items():
        if k in NUMBERS or k in {'a_reported_count','b_reported_count'}:
            if type(v) is int or (v is None and k.endswith('reported_count')): result[k] = v
        elif k in {'same_order_ids','same_database_state'} and type(v) is bool: result[k] = v
        elif k in DATES and isinstance(v,str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',v): result[k] = v
        elif k in {'status','a_status','b_status'} and (v is None or isinstance(v,str) and v in STATUSES | {'verified','needs_context','conflicting_evidence','unsupported_comparison','missing_or_changed_reference','invalid_input'}): result[k] = v
        elif k in {'source_table','table_name'} and v in ('orders','orders_duplicate_test'): result[k] = v
        elif k in {'a_counting_method','b_counting_method'} and v in ('COUNT(*)','COUNT(DISTINCT order_id)'): result[k] = v
        elif k == 'finding_code' and isinstance(v,str) and v in CAUSES: result[k] = v
        elif k in {'facts','report_a_period','report_b_period'} and isinstance(v,dict): result[k] = public_fields(v)
        elif k == 'excluded_by_status' and isinstance(v,dict): result[k] = {a:b for a,b in v.items() if a in STATUSES and type(b) is int}
        elif k == 'reference_ids': result[k] = reference_ids(v)
        elif k == 'references': result[k] = public_refs(v)
    return result


# An investigation covers one pair of reports. A conflict remains open unless
# a later successful primary verification proves the exact same comparison,
# including both originally reported counts. Missing identity fails closed.
_COMPARISON_KEYS = ('source_table', 'same_database_state',
    'a_start_date', 'a_end_date_exclusive', 'a_status', 'a_counting_method',
    'b_start_date', 'b_end_date_exclusive', 'b_status', 'b_counting_method',
    'a_reported_count', 'b_reported_count')

def _comparison_identity(args):
    if not isinstance(args, dict) or not all(k in args for k in _COMPARISON_KEYS):
        return None
    if args['source_table'] not in ('orders', 'orders_duplicate_test') or args['same_database_state'] is not True:
        return None
    if any(type(args[k]) is not int or args[k] < 0 for k in ('a_reported_count', 'b_reported_count')):
        return None
    for prefix in ('a_', 'b_'):
        if args[prefix+'status'] not in STATUSES or args[prefix+'counting_method'] not in ('COUNT(*)','COUNT(DISTINCT order_id)'):
            return None
        for field in ('start_date', 'end_date_exclusive'):
            v = args[prefix+field]
            if not isinstance(v, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', v):
                return None
    return tuple(args[k] for k in _COMPARISON_KEYS)

def _unresolved_conflict(tool_results):
    pending = []
    for item in tool_results or []:
        if not isinstance(item, dict) or item.get('tool') != 'verify_discrepancy':
            continue
        out = item.get('result')
        if not isinstance(out, dict):
            continue
        identity = _comparison_identity(item.get('args'))
        if out.get('status') == 'conflicting_evidence':
            pending.append(identity)
        elif (out.get('status') == 'verified' and identity is not None
              and 'error' not in item and 'error' not in out
              and out.get('finding_code') in CAUSES):
            facts = out.get('facts')
            a, b = identity[-2:]
            if (isinstance(facts, dict)
                and all(type(facts.get(k)) is int for k in ('report_a_count','report_b_count','difference'))
                and facts['report_a_count'] == a and facts['report_b_count'] == b
                and facts['difference'] == a-b):
                pending = [key for key in pending if key != identity]
    return bool(pending)


class AgentResponse(BaseModel):
    mode: Literal['agent']
    status: Literal['answered','failed','needs_context','more_checks_needed','insufficient_evidence','report_not_verified']
    answer: str
    execution_status: Literal['completed','completed_with_errors','failed']
    execution_errors: list[str]
    evidence_status: str | None
    missing_info: list[str]
    validation_errors: list[str]
    report_validation: dict[str,bool] | None
    report_source: str | None
    rules_used: list[str]
    selected_tools: list[str]
    investigation_attempts: int
    investigation_stop_reason: str | None
    most_likely_cause: str | None
    tool_results: list[dict[str,Any]]

@app.get('/')
def home():
    return {'service':'DataTrace AI','docs':'/docs','health':'/health'}

@app.get('/health')
def health():
    try:
        from tools.investigation import open_read_only
        with closing(open_read_only(DB)) as conn:
            conn.execute('SELECT order_id FROM orders LIMIT 1').fetchone()
    except Exception:
        log.exception('Database check failed')
        raise HTTPException(503, 'Database unavailable')
    return {'status':'ok','database':'read_only_available','gemini_key_configured':bool(os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')),'agent_live_verified':_agent_verified.is_set()}

@app.post('/api/investigate', response_model=AgentResponse)
def investigate_agent(request: AgentRequest):
    if not (os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')):
        raise HTTPException(503,'Gemini API key is not configured on the server')
    try:
        from agent.graph import run_agent
        state = run_agent(request.model_dump())
    except Exception:
        log.exception('Agent unavailable')
        return agent_response({'execution_status':'failed','execution_errors':['Agent unavailable']})
    result = agent_response(state)
    if result['status'] == 'answered' and result['execution_status'] == 'completed':
        _agent_verified.set()
    return result


def agent_response(state: dict) -> dict:
    """Translate AgentState without rerunning tools or overriding the graph."""
    execution = state.get('execution_status')
    evidence = state.get('evidence_status')
    validation = state.get('report_validation')
    valid = isinstance(validation, dict) and validation.get('valid') is True
    source = state.get('report_source')
    clarification = state.get('clarification_message')
    # Keep computed results, not rejected model prose or raw order IDs.
    results = []
    verified = []
    allowed = TOOLS
    for item in state.get('tool_results') or []:
        if not isinstance(item, dict) or item.get('tool') not in allowed or 'error' in item:
            continue
        out = item.get('result')
        if not isinstance(out, (dict, list)):
            continue
        if isinstance(out, dict):
            out = public_fields(out)
        else:
            out = public_refs(out)
        entry = {'tool': item['tool'], 'args': public_fields(item.get('args')), 'result': out}
        results.append(entry)
        if item['tool'] == 'verify_discrepancy' and isinstance(out, dict) and out.get('status') == 'verified':
            verified.append(out)
    # Reuse the existing Agent validator's deterministic basic-check path.
    # Do not infer a cause from model judgement or run tools again.
    unresolved_conflict = _unresolved_conflict(state.get('tool_results'))
    cause_code = None
    if unresolved_conflict:
        pass  # Neither a basic check nor model validation can override an open conflict.
    elif verified:
        codes = {v.get('finding_code') for v in verified}
        if (len(codes) == 1 and all(v.get('finding_code') in CAUSES
                and isinstance(v.get('facts'), dict)
                and all(type(v['facts'].get(k)) is int for k in ('report_a_count','report_b_count','difference'))
                for v in verified) and all(v['facts'] == verified[0]['facts'] for v in verified)):
            cause_code = verified[0]['finding_code']
    elif evidence == 'sufficient' and valid and source == 'model':
        from agent.validation import _basic_findings
        settings = state.get('report_settings') or {}
        findings = _basic_findings(settings.get('report_a') or {},
                                   settings.get('report_b') or {},
                                   state.get('tool_results') or [])
        if len(findings) == 1 and findings <= CAUSES:
            cause_code = next(iter(findings))
    # Do not expose provider exceptions, filesystem paths or API credentials.
    errors = []
    for item in state.get('tool_results') or []:
        if isinstance(item, dict) and 'error' in item:
            name = item.get('tool')
            errors.append(f"{name if name in allowed else 'Investigation tool'} failed.")
    if state.get('execution_errors') and not errors:
        errors.append('Agent execution encountered an error; check server diagnostics.')
    if execution not in ('completed', 'completed_with_errors'):
        execution = 'failed'
        if not errors:
            errors.append('Agent workflow failed.')
        status, answer = 'failed', 'Investigation execution failed. Please retry.'
    elif clarification or state.get('missing_info') or state.get('validation_errors'):
        status, answer = 'needs_context', clarification or 'Required report settings are missing or invalid.'
    elif evidence == 'more_checks_needed':
        status, answer = 'more_checks_needed', 'Further checks are needed; no cause is confirmed.'
    elif evidence != 'sufficient':
        status, answer = 'insufficient_evidence', 'The available evidence does not establish a cause.'
    elif unresolved_conflict:
        status, answer = 'report_not_verified', 'Reported counts or comparison evidence conflict and the conflict has not been resolved. Only available computed results are shown.'
    elif not valid or source != 'model' or not state.get('final_response'):
        status, answer = 'report_not_verified', 'Computed evidence is available, but the written report did not pass verification. Only computed results are shown.'
    elif cause_code is None:
        status, answer = 'report_not_verified', 'The written report is not supported by a consistent computed cause. Only available computed results are shown.'
    else:
        status, answer = 'answered', state['final_response']
    # A rejected report or incomplete investigation never exposes a final cause.
    cause = cause_code if status == 'answered' else None
    # On failed/clarification responses there is no completed investigation to display.
    if status in ('failed', 'needs_context'):
        results = []
    return {'mode':'agent','status':status,'answer':answer,'execution_status':execution,
            'execution_errors':errors, 'evidence_status':evidence,
            'missing_info':state.get('missing_info') or [],
            'validation_errors':state.get('validation_errors') or [],
            'report_validation':{'valid':valid} if isinstance(validation, dict) else None,
            'report_source':source, 'rules_used':reference_ids(state.get('rules_used')),
            'selected_tools':[t for t in (state.get('selected_tools') or []) if t in TOOLS],
            'investigation_attempts':state.get('investigation_attempts',0),
            'investigation_stop_reason':state.get('investigation_stop_reason'),
            'most_likely_cause':cause, 'tool_results':results}

@app.post('/api/evidence')
def investigate_evidence(request: EvidenceRequest):
    try:
        from tools.investigation import open_read_only
        from rag.rag_answer import investigate
        with closing(open_read_only(DB)) as conn:
            result = investigate(conn, request.model_dump(exclude_none=True))
        return {'mode':'offline_evidence', **result}
    except ValueError:
        raise HTTPException(422,'Invalid report settings or date values')
    except (sqlite3.Error, OSError):
        log.exception('Evidence data unavailable')
        raise HTTPException(503,'Evidence data unavailable')
    except Exception:
        log.exception('Evidence investigation failed')
        raise HTTPException(500,'Evidence investigation failed')
