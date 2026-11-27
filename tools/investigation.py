"""Read-only, bounded order-count comparisons; no model or agent calls."""
from datetime import datetime
import sqlite3
from collections import Counter
from .data_tools import validate_inputs, VALID_STATUSES

class MissingContext(ValueError):
    pass

class UnsupportedComparison(ValueError):
    pass

class EvidenceConflict(ValueError):
    pass

METHODS = {'COUNT(*)', 'COUNT(DISTINCT order_id)'}
TABLES = {'orders', 'orders_duplicate_test'}


def validate_request(request):
    if not isinstance(request, dict):
        raise MissingContext('Provide report settings.')
    if not isinstance(request.get('question'), str) or not request['question'].strip():
        raise MissingContext('Provide the investigation question.')
    table = request.get('source_table')
    if table not in TABLES:
        raise UnsupportedComparison('Source table must be orders or orders_duplicate_test.')
    if request.get('date_field') != 'order_purchase_timestamp':
        raise UnsupportedComparison('This KPI uses order_purchase_timestamp.')
    if request.get('same_database_state') is not True:
        raise MissingContext('Confirm that both reports use the same database state.')
    reports = []
    for key, label in (('report_a', 'Report A'), ('report_b', 'Report B')):
        report = request.get(key)
        if not isinstance(report, dict):
            raise MissingContext(f'Provide {label} settings.')
        for field in ('start_date', 'end_date_exclusive', 'status', 'counting_method'):
            value = report.get(field)
            if not isinstance(value, str) or value.strip().lower() in ('', 'unknown', 'null', 'unspecified'):
                raise MissingContext(f'Provide {label} {field}. Use all explicitly for no status filter.')
        status = report['status']
        validate_inputs(report['start_date'], report['end_date_exclusive'], None if status == 'all' else status)
        if report['counting_method'] not in METHODS:
            raise UnsupportedComparison('Only COUNT(*) and COUNT(DISTINCT order_id) are supported.')
        reports.append({k: report[k] for k in ('start_date','end_date_exclusive','status','counting_method')})
    return table, reports[0], reports[1]


def calculate(conn, request):
    """One SELECT snapshot; caller must provide a read-only SQLite connection.
    No source rows or IDs leave this module. Classification uses explicit
    settings plus membership checks, never a coincidentally matching difference.
    """
    table, a, b = validate_request(request)
    # PRAGMA reads only; require query_only so accidental future writes fail.
    if conn.execute('PRAGMA query_only').fetchone()[0] != 1:
        raise ValueError('Enable PRAGMA query_only = ON on a read-only connection.')
    query = f'SELECT order_id, order_status, order_purchase_timestamp FROM {table}'
    rows = conn.execute(query).fetchall()
    identities = {}
    for oid, status, ts in rows:
        if not isinstance(oid, str) or not oid.strip():
            raise EvidenceConflict('Missing order IDs prevent this distinct-order comparison.')
        if status not in VALID_STATUSES:
            raise EvidenceConflict('Missing or unsupported recorded order status.')
        try:
            dt = datetime.fromisoformat(ts)
            if dt.tzinfo is not None:
                raise ValueError('timezone')
        except (TypeError, ValueError):
            raise EvidenceConflict('Purchase timestamps must be valid timezone-naive ISO timestamps.')
        if oid in identities and identities[oid] != (status, ts):
            raise EvidenceConflict('Repeated IDs have conflicting statuses or purchase timestamps.')
        identities[oid] = (status, ts)
    def selected(report):
        return [row for row in rows if datetime.fromisoformat(report['start_date']) <= datetime.fromisoformat(row[2]) < datetime.fromisoformat(report['end_date_exclusive'])
                and (report['status'] == 'all' or row[1] == report['status'])]
    ar, br = selected(a), selected(b)
    ai, bi = {r[0] for r in ar}, {r[0] for r in br}
    def count(report, subset, ids):
        return len(subset) if report['counting_method'] == 'COUNT(*)' else len(ids)
    ac, bc = count(a, ar, ai), count(b, br, bi)
    facts = {'report_a_count':ac, 'report_b_count':bc, 'difference':ac-bc}
    same_dates = (a['start_date'],a['end_date_exclusive']) == (b['start_date'],b['end_date_exclusive'])
    distinct = a['counting_method'] == b['counting_method'] == 'COUNT(DISTINCT order_id)'
    if a == b:
        if ac != bc or ai != bi:
            raise EvidenceConflict('Matching settings produced inconsistent results.')
        finding = 'matching_settings'
        facts['same_order_ids'] = True
    elif same_dates and a['status'] == b['status'] and a['counting_method'] == 'COUNT(*)' and b['counting_method'] == 'COUNT(DISTINCT order_id)':
        finding = 'duplicate_rows'
        occurrences = Counter(row[0] for row in ar)
        facts.update(extra_duplicate_rows=len(ar)-len(ai),
                     repeated_order_id_count=sum(v>1 for v in occurrences.values()))
        if a['status'] == 'delivered':
            facts['delivered_order_kpi'] = len(ai)
    elif distinct and same_dates and a['status'] == 'all' and b['status'] == 'delivered':
        finding = 'status_filter'
        excluded = ai-bi
        breakdown = Counter(identities[oid][0] for oid in excluded)
        facts['excluded_by_status'] = dict(sorted(breakdown.items()))
        if not bi <= ai or sum(breakdown.values()) != ac-bc:
            raise EvidenceConflict('Status-set decomposition failed.')
    elif distinct and a['status'] == b['status']:
        finding = 'date_range'
        facts.update(only_in_a=len(ai-bi), only_in_b=len(bi-ai))
        if len(ai-bi)-len(bi-ai) != ac-bc:
            raise EvidenceConflict('Date-set decomposition failed.')
    elif (distinct and a['status']=='all' and b['status']=='delivered'
          and a['start_date']==b['start_date'] and a['end_date_exclusive'] > b['end_date_exclusive']):
        finding = 'status_then_date'
        middle = {r[0] for r in ar if r[1]=='delivered'}
        status_set, date_set = ai-middle, middle-bi
        if not bi <= middle <= ai or status_set & date_set or status_set | date_set != ai-bi:
            raise EvidenceConflict('Combined membership proof failed.')
        facts.update(intermediate_delivered_count=len(middle),
                     status_contribution=len(status_set), date_contribution=len(date_set),
                     overlap_count=0, excluded_union_count=len(status_set|date_set))
    else:
        raise UnsupportedComparison('This combination is outside the supported comparison contract.')
    # Reported counts never establish a cause. If supplied, reproduce them.
    reported = request.get('reported_counts')
    if reported is not None:
        if not isinstance(reported, dict) or set(reported) != {'report_a','report_b'}:
            raise MissingContext('Provide both reported counts or omit reported_counts.')
        if any(type(reported[k]) is not int or reported[k] < 0 for k in reported):
            raise EvidenceConflict('Reported counts must be non-negative integers.')
        if reported['report_a'] != ac or reported['report_b'] != bc:
            raise EvidenceConflict('Computed results do not reproduce the supplied report counts.')
    return {'finding_code':finding,'facts':facts,'report_a':a,'report_b':b,
            'source_table':table,'synthetic':table=='orders_duplicate_test',
            'provenance':'fresh_read_only_sql_single_select_snapshot',
            'source_rows_scanned':len(rows)}


def open_read_only(path):
    from pathlib import Path
    path=Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    conn=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    conn.execute('PRAGMA query_only = ON')
    return conn
