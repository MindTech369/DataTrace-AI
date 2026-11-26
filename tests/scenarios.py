import contextlib
"""Eight reproducible scenarios. Synthetic fixtures exist only in memory."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import sqlite3
import pandas as pd
from tools.investigation import open_read_only

ROOT=Path(__file__).resolve().parents[1]
NAMES={1:'Status filter',2:'Date boundary',3:'Duplicate records (10)',4:'Different month',
       5:'Combined causes',6:'No discrepancy',7:'Missing report context',8:'Different duplicate count (25)'}
QUESTIONS={
1:'Why do January order counts differ when one report includes all statuses and the other includes only delivered? RULE-01 status filter.',
2:'Why do delivered order counts differ when one date range includes January 31 and the other excludes it? RULE-02 Date Range.',
3:'How should duplicate order IDs affect distinct order counts? RULE-03 Duplicate Orders.',
4:'Why do February order counts differ when one report includes all statuses and the other only delivered? RULE-01 Status Filter.',
5:'Two reports use different order status filters and date ranges. How should both differences be investigated? RULE-01 Status Filter RULE-02 Date Range.',
6:'Compare reports using the same date range, order status filter and distinct order counting method.',
7:'Report B status filter is unknown. Can a numeric difference establish a cause? RULE-04 Evidence and Limitations.',
8:'How should duplicate order IDs affect distinct order counts? RULE-03 Duplicate Orders.'}

def request_for(number):
    report={'start_date':'2018-01-01','end_date_exclusive':'2018-02-01',
            'status':'delivered','counting_method':'COUNT(DISTINCT order_id)'}
    request={'question':QUESTIONS[number],'source_table':'orders',
             'date_field':'order_purchase_timestamp','same_database_state':True,
             'report_a':deepcopy(report),'report_b':deepcopy(report)}
    if number in (1,4,5,7):request['report_a']['status']='all'
    if number in (2,5):request['report_b']['end_date_exclusive']='2018-01-31'
    if number==4:
        for k in ('report_a','report_b'):
            request[k].update(start_date='2018-02-01',end_date_exclusive='2018-03-01')
    if number in (3,8):
        request['source_table']='orders_duplicate_test'
        request['report_a']['counting_method']='COUNT(*)'
    if number==7:request['report_b']['status']=None
    return request


def load_csv(root=ROOT):
    frame=pd.read_csv(Path(root)/'data/olist_orders_dataset.csv',dtype=str)
    return frame[['order_id','order_status','order_purchase_timestamp']]


def verify_original(root=ROOT):
    frame=load_csv(root)
    with contextlib.closing(open_read_only(Path(root)/'data/datatrace.db')) as conn:
        db=pd.read_sql_query('SELECT order_id, order_status, order_purchase_timestamp FROM orders',conn)
    pd.testing.assert_frame_equal(frame.sort_values('order_id').reset_index(drop=True),
                                  db.sort_values('order_id').reset_index(drop=True))
    assert len(frame)==99441 and frame.order_id.notna().all() and frame.order_id.is_unique
    assert frame.order_status.notna().all() and frame.order_purchase_timestamp.notna().all()
    pd.to_datetime(frame.order_purchase_timestamp,errors='raise')
    return {'rows':len(frame),'csv_matches_database':True,'unique_nonmissing_order_ids':True}


@contextmanager
def case_connection(number,root=ROOT):
    if number not in (3,8):
        conn=open_read_only(Path(root)/'data/datatrace.db')
    else:
        df=load_csv(root)
        dt=pd.to_datetime(df.order_purchase_timestamp,errors='raise')
        base=df.loc[(dt>='2018-01-01')&(dt<'2018-02-01')&df.order_status.eq('delivered')].sort_values('order_id')
        assert len(base)==7069 and base.order_id.is_unique
        copies=10 if number==3 else 25
        fixture=pd.concat([base,base.head(copies)],ignore_index=True)
        conn=sqlite3.connect(':memory:')
        fixture.to_sql('orders_duplicate_test',conn,index=False)
        conn.execute('PRAGMA query_only=ON')
    try:yield conn
    finally:conn.close()


def independent_facts(number,root=ROOT):
    """Pandas + CSV reference independent of tools.investigation implementation."""
    req=request_for(number)
    if number==7:return None
    df=load_csv(root)
    dates=pd.to_datetime(df.order_purchase_timestamp,errors='raise')
    def subset(r):
        mask=(dates>=pd.Timestamp(r['start_date']))&(dates<pd.Timestamp(r['end_date_exclusive']))
        if r['status']!='all':mask &= df.order_status.eq(r['status'])
        return df.loc[mask]
    a,b=subset(req['report_a']),subset(req['report_b'])
    ai,bi=set(a.order_id),set(b.order_id)
    ac,bc=len(ai),len(bi)
    if number in (3,8):ac+=10 if number==3 else 25
    facts={'report_a_count':ac,'report_b_count':bc,'difference':ac-bc}
    if number in (1,4):
        counts=a.loc[~a.order_id.isin(b.order_id)].groupby('order_status').order_id.nunique()
        facts['excluded_by_status']={str(k):int(v) for k,v in counts.items()}
    elif number==2:facts.update(only_in_a=len(ai-bi),only_in_b=len(bi-ai))
    elif number in (3,8):facts.update(extra_duplicate_rows=ac-bc,repeated_order_id_count=ac-bc,delivered_order_kpi=bc)
    elif number==5:
        middle=set(a.loc[a.order_status.eq('delivered')].order_id)
        status,date=ai-middle,middle-bi
        assert bi<=middle<=ai and not status&date and status|date==ai-bi
        facts.update(intermediate_delivered_count=len(middle),status_contribution=len(status),
                     date_contribution=len(date),overlap_count=len(status&date),excluded_union_count=len(status|date))
    else:facts['same_order_ids']=ai==bi
    return facts
