"""Default: fresh SQL evidence, retrieval and controlled answer; no API."""
import argparse,json,sys
from rag.rag_answer import prepare_investigation,render_answer,generate_answer,investigate
from tests.scenarios import request_for,case_connection

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario',type=int,choices=range(1,9),default=1)
    parser.add_argument('--generate',action='store_true',help='One paid structured model request, then controlled rendering.')
    parser.add_argument('--model',default='gpt-4.1-mini')
    args=parser.parse_args()
    with case_connection(args.scenario) as conn:
        request=request_for(args.scenario)
        if args.scenario==7:
            result=investigate(conn,request)
        else:
            prepared=prepare_investigation(conn,request)
            if args.generate:
                import os
                from getpass import getpass
                from openai import OpenAI
                key=os.environ.get('OPENAI_API_KEY','').strip() or getpass('OpenAI API key (hidden): ').strip()
                if not key:raise ValueError('API key required.')
                with OpenAI(api_key=key,max_retries=0,timeout=30.0) as client:
                    result=generate_answer(client,prepared,model=args.model,max_repairs=0)
            else:result=render_answer(prepared)
    print(result['answer'])
    print('\nAnswer source:',result.get('answer_source','missing-context guard'))
    print('Model tested:',result['model_tested'])
    print('Model contract validated:',result.get('model_contract_validated',False))
    return 0
if __name__=='__main__':sys.exit(main())
