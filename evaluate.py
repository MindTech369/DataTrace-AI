"""Offline by default. --generate explicitly adds up to seven paid API requests."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,argparse,sys
from rag.rag_answer import VERSION,prepare_investigation,render_answer,generate_answer,investigate
from tests.scenarios import ROOT,NAMES,request_for,case_connection,verify_original,independent_facts

def fingerprint(root=ROOT):
    selected=list(Path(root).glob('rag/**/*.py'))+list(Path(root).glob('rag/**/*.md'))+list(Path(root).glob('tools/*.py'))+list(Path(root).glob('tests/*.py'))
    selected += list(Path(root).glob('*.py'))+list(Path(root).glob('requirements*.txt'))+list(Path(root).glob('tests/*.ipynb'))
    selected += [Path(root)/'rag/knowledge_manifest.json',Path(root)/'data/datatrace.db',Path(root)/'data/olist_orders_dataset.csv']
    return {str(p.relative_to(root)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(selected)}

def run_evaluation(client=None,model='gpt-4.1-mini',root=ROOT):
    before=fingerprint(root)
    validation=verify_original(root)
    cases=[]
    for n in range(1,9):
        record={'scenario_id':n,'name':NAMES[n],'request':request_for(n)}
        with case_connection(n,root) as conn:
            if n==7:
                result=investigate(conn,record['request'])
                assert result['status']=='needs_context'
                record.update(status='guard_passed',result=result,model_tested=False)
            else:
                prepared=prepare_investigation(conn,record['request'])
                expected=independent_facts(n,root)
                assert prepared.as_dict()['evidence']['facts']==expected, f'Independent reference mismatch scenario {n}'
                record.update(prepared=prepared.as_dict(),independent_csv_match=True,
                              status='offline_checks_passed',result=render_answer(prepared))
                if client is not None:
                    try:
                        record['result']=generate_answer(client,prepared,model=model,max_repairs=0)
                        record['status']='model_contract_passed_rendered_answer_pending_review'
                    except Exception as exc:
                        # Do not log authentication messages that might contain key fragments.
                        record.update(status='model_call_or_contract_failed',error_type=type(exc).__name__,
                                      attempts=getattr(exc,'rag_attempts',[]))
        cases.append(record)
    after=fingerprint(root)
    assert before==after, 'A source, data or knowledge file changed during evaluation.'
    return {'version':VERSION,'saved_at_utc':datetime.now(timezone.utc).isoformat(),
            'mode':'live_model_contract' if client else 'offline_components_and_renderer',
            'database_and_csv':validation,'source_sha256':before,'source_unchanged':True,'cases':cases,
            'scope':'Eight controlled workflows; not eight independent free-form model passes. Final prose is controlled rendering.'}

def save_evaluation(record,root=ROOT):
    directory=Path(root)/'tests/evaluation/current';directory.mkdir(parents=True,exist_ok=True)
    path=directory/('evaluation_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')+'.json')
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    return path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate',action='store_true',help='Send seven paid model requests; no retries. Default: no API.')
    parser.add_argument('--model',default='gpt-4.1-mini')
    args=parser.parse_args()
    if args.generate:
        # Complete offline preflight before asking for a key or making requests.
        run_evaluation()
        import os
        from getpass import getpass
        from openai import OpenAI
        key=os.environ.get('OPENAI_API_KEY','').strip() or getpass('OpenAI API key (hidden): ').strip()
        if not key:raise ValueError('API key required.')
        with OpenAI(api_key=key,max_retries=0,timeout=30.0) as client:
            record=run_evaluation(client=client,model=args.model)
    else:record=run_evaluation()
    for case in record['cases']:print(f"Scenario {case['scenario_id']}: {case['status']}")
    print('Saved:',save_evaluation(record))
    print('Original data unchanged. '+('Model requests attempted; review their recorded status.' if args.generate else 'No OpenAI request was sent.'))
    if any(c['status']=='model_call_or_contract_failed' for c in record['cases']):return 1
    return 0
if __name__=='__main__':sys.exit(main())
