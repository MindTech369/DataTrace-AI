from tests.scenarios import case_connection,request_for
from rag.rag_answer import prepare_investigation,render_answer,VERSION

def main():
    with case_connection(1) as conn:
        prepared=prepare_investigation(conn,request_for(1))
        facts=prepared.as_dict()['evidence']['facts']
        assert (facts['report_a_count'],facts['report_b_count'],facts['difference'])==(7269,7069,200)
        assert render_answer(prepared)['citation_ids_valid']
    print('PASS: Database, baseline, knowledge integrity, retrieval and controlled answer.')
    print('Version:',VERSION)
    print('No database changes or OpenAI request.')
if __name__=='__main__':main()
