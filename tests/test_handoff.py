import contextlib
import unittest,json,sqlite3,tempfile,hashlib,shutil
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
from rag.rag_answer import (prepare_investigation,render_answer,generate_answer,validate_contract,
    investigate,load_retriever,KnowledgeMismatch,ModelContractError,REQUIRED)
from tools.investigation import calculate,MissingContext,UnsupportedComparison,EvidenceConflict,open_read_only
from tools import data_tools
from tests.scenarios import ROOT,request_for,case_connection,independent_facts,verify_original

class FakeClient:
    def __init__(self,outputs):
        self.outputs=list(outputs); self.calls=0; self.responses=self
    def create(self,**kwargs):
        self.calls+=1
        value=self.outputs.pop(0)
        if isinstance(value,Exception): raise value
        return SimpleNamespace(output_text=value,status='completed',id=f'fake-{self.calls}',model='fake-test-model',
                               usage=SimpleNamespace(input_tokens=10,output_tokens=20))

class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prepared={}
        for n in (1,2,3,4,5,6,8):
            with case_connection(n) as conn:cls.prepared[n]=prepare_investigation(conn,request_for(n))

    def test_database_matches_independent_csv(self):
        self.assertEqual(verify_original()['rows'],99441)

    def test_all_seven_facts_match_independent_csv(self):
        for n,p in self.prepared.items():
            with self.subTest(n=n):self.assertEqual(p.as_dict()['evidence']['facts'],independent_facts(n))

    def test_original_tools_agree(self):
        with case_connection(1) as conn:
            for n in (1,4):
                r=request_for(n)['report_a']; result=data_tools.check_status_filter_sql(conn,r['start_date'],r['end_date_exclusive'])
                self.assertEqual(result['difference'],self.prepared[n].as_dict()['evidence']['facts']['difference'])
            self.assertEqual(data_tools.count_orders_sql(conn,'2018-01-01','2018-01-31',status='delivered'),6818)
        for n in (3,8):
            with case_connection(n) as conn:
                result=data_tools.check_duplicates_sql(conn,'orders_duplicate_test')
                self.assertEqual(result['extra_duplicate_rows'],10 if n==3 else 25)

    def test_reference_coverage_and_renderer(self):
        for n,p in self.prepared.items():
            with self.subTest(n=n):
                result=render_answer(p); answer=result['answer']
                self.assertLess(len(answer.split()),250)
                self.assertTrue(result['citation_ids_valid'])
                self.assertFalse(result['model_tested'])
                self.assertEqual([line for line in answer.splitlines() if line[:2] in ('1.','2.','3.','4.')],
                    ['1. Finding','2. Computed evidence','3. Relevant rules','4. Limitations'])
                for cid in result['cited_references']:self.assertIn('['+cid+']',answer)
                self.assertIn('[computed_evidence]',answer)

    def test_required_reference_missing_blocks(self):
        real=load_retriever()
        with patch.object(real,'retrieve',return_value=[]),patch('rag.rag_answer.load_retriever',return_value=real):
            with case_connection(1) as conn:
                with self.assertRaises(KnowledgeMismatch):prepare_investigation(conn,request_for(1))

    def test_knowledge_edits_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            for f in (ROOT/'rag/knowledge_base').glob('*.md'):shutil.copy(f,folder)
            path=Path(folder)/'investigation_rules.md';path.write_text(path.read_text()+'\nChanged rule.')
            with self.assertRaises(KnowledgeMismatch):load_retriever(folder)

    def test_windows_line_endings_supported(self):
        with tempfile.TemporaryDirectory() as folder:
            for f in (ROOT/'rag/knowledge_base').glob('*.md'):
                (Path(folder)/f.name).write_bytes(f.read_text().replace('\n','\r\n').encode())
            self.assertTrue(load_retriever(folder).chunks)

    def test_unknown_filter_blocks_even_with_evidence(self):
        for include_evidence in (False,True):
            req=request_for(7)
            if include_evidence:req['computed_evidence']={'difference':200}
            with case_connection(7) as conn:
                result=investigate(conn,req)
                self.assertEqual(result['status'],'needs_context')
                self.assertIn('cannot be determined',result['answer'])

    def test_missing_all_status_fields_blocks(self):
        req=request_for(1)
        for k in ('report_a','report_b'):req[k].pop('status')
        with case_connection(1) as conn:
            with self.assertRaises(MissingContext):calculate(conn,req)

    def test_unknown_same_database_state_blocks(self):
        req=request_for(1);req['same_database_state']=None
        with case_connection(1) as conn:
            with self.assertRaises(MissingContext):calculate(conn,req)

    def test_invalid_dates_are_rejected(self):
        req=request_for(1);req['report_a']['start_date']='2018-02-30'
        with case_connection(1) as conn:
            with self.assertRaises(ValueError):calculate(conn,req)

    def test_unsupported_table_cannot_execute_sql(self):
        req=request_for(1);req['source_table']='orders; DROP TABLE orders'
        with case_connection(1) as conn:
            with self.assertRaises(UnsupportedComparison):calculate(conn,req)

    def test_purchase_field_required(self):
        req=request_for(1);req['date_field']='order_delivered_customer_date'
        with case_connection(1) as conn:
            with self.assertRaises(UnsupportedComparison):calculate(conn,req)

    def test_reported_counts_conflict_not_explained(self):
        req=request_for(1);req['reported_counts']={'report_a':9000,'report_b':7069}
        with case_connection(1) as conn:
            self.assertEqual(investigate(conn,req)['status'],'conflicting_evidence')

    def test_unverified_payload_evidence_is_not_used(self):
        req=request_for(5);req['computed_evidence']={'status_contribution':451,'date_contribution':251}
        with case_connection(5) as conn:
            self.assertEqual(calculate(conn,req)['facts']['status_contribution'],200)

    def test_no_original_database_changes(self):
        path=ROOT/'data/datatrace.db';before=hashlib.sha256(path.read_bytes()).hexdigest()
        for n in (3,8):
            with case_connection(n) as conn:calculate(conn,request_for(n))
        self.assertEqual(before,hashlib.sha256(path.read_bytes()).hexdigest())

    def test_read_only_connection_blocks_writes(self):
        with contextlib.closing(open_read_only(ROOT/'data/datatrace.db')) as conn:
            with self.assertRaises(sqlite3.OperationalError):conn.execute('CREATE TABLE should_not_exist (x)')

    def test_prepared_view_cannot_mutate_original(self):
        view=self.prepared[5].as_dict();view['evidence']['facts']['status_contribution']=451
        self.assertEqual(self.prepared[5].as_dict()['evidence']['facts']['status_contribution'],200)

    def test_old_payloads_are_not_accepted(self):
        client=FakeClient([])
        with self.assertRaises(TypeError):generate_answer(client,{'computed_evidence':{'difference':200}})
        self.assertEqual(client.calls,0)

    def test_valid_model_contract_and_provenance(self):
        p=self.prepared[5];raw=json.dumps(p.as_dict()['expected_contract']);client=FakeClient([raw])
        result=generate_answer(client,p)
        self.assertEqual(client.calls,1)
        self.assertTrue(result['model_contract_validated'])
        self.assertEqual(result['answer_source'],'controlled_evidence_renderer')
        self.assertEqual(result['answer'],render_answer(p)['answer'])

    def test_wrong_451_contribution_is_rejected(self):
        p=self.prepared[5];obj=p.as_dict()['expected_contract'];obj['facts']['status_contribution']=451
        client=FakeClient([json.dumps(obj)])
        with self.assertRaises(ModelContractError) as caught:generate_answer(client,p)
        self.assertEqual(client.calls,1)
        self.assertEqual(caught.exception.rag_attempts[0]['status'],'rejected')

    def test_extra_prose_and_wrong_citation_rejected(self):
        p=self.prepared[1];expected=p.as_dict()['expected_contract']
        for variant in ('extra','citation','missing'):
            obj=deepcopy(expected)
            if variant=='extra':obj['answer']='The most likely cause is duplicates.'
            if variant=='citation':obj['reference_ids']=['RULE-01']
            if variant=='missing':obj.pop('facts')
            with self.subTest(variant=variant),self.assertRaises(ValueError):validate_contract(json.dumps(obj),expected)

    def test_booleans_and_duplicate_keys_not_numbers(self):
        expected={'finding_code':'x','facts':{'count':1},'reference_ids':[]}
        for raw in ('{"finding_code":"x","facts":{"count":true},"reference_ids":[]}',
                    '{"finding_code":"x","facts":{"count":1,"count":1},"reference_ids":[]}',
                    '{"finding_code":"x","facts":{"count":NaN},"reference_ids":[]}'):
            with self.assertRaises(ValueError):validate_contract(raw,expected)

    def test_repair_is_bounded_and_usage_includes_failure(self):
        p=self.prepared[4];raw=json.dumps(p.as_dict()['expected_contract']);client=FakeClient(['invalid',raw])
        result=generate_answer(client,p,max_repairs=1)
        self.assertEqual(client.calls,2);self.assertEqual(result['input_tokens'],20);self.assertEqual(result['output_tokens'],40)
        client=FakeClient(['invalid','invalid'])
        with self.assertRaises(ModelContractError):generate_answer(client,p,max_repairs=1)
        self.assertEqual(client.calls,2)

    def test_repair_setting_rejected_before_call(self):
        client=FakeClient([])
        for value in (True,2,-1,'1'):
            with self.assertRaises(ValueError):generate_answer(client,self.prepared[1],max_repairs=value)
        self.assertEqual(client.calls,0)

    def test_conflicting_duplicate_records_refused(self):
        conn=sqlite3.connect(':memory:')
        conn.execute('CREATE TABLE orders(order_id, order_status, order_purchase_timestamp)')
        conn.executemany('INSERT INTO orders VALUES (?,?,?)',[('a','delivered','2018-01-02'),('a','canceled','2018-01-02')])
        conn.execute('PRAGMA query_only=ON')
        try:
            with self.assertRaises(EvidenceConflict):calculate(conn,request_for(1))
        finally:conn.close()

    def test_unknown_purchase_timestamp_not_silently_excluded(self):
        conn=sqlite3.connect(':memory:')
        conn.execute('CREATE TABLE orders(order_id, order_status, order_purchase_timestamp)')
        conn.execute('INSERT INTO orders VALUES (?,?,?)',('a','delivered',None));conn.execute('PRAGMA query_only=ON')
        try:
            with self.assertRaises(EvidenceConflict):calculate(conn,request_for(1))
        finally:conn.close()

    def test_numbers_are_calculated_not_hardcoded(self):
        conn=sqlite3.connect(':memory:')
        conn.execute('CREATE TABLE orders(order_id, order_status, order_purchase_timestamp)')
        conn.executemany('INSERT INTO orders VALUES (?,?,?)',[
            ('a','delivered','2018-01-02'),('b','delivered','2018-01-31'),('c','canceled','2018-01-31')])
        conn.execute('PRAGMA query_only=ON')
        try:
            f=calculate(conn,request_for(5))['facts']
            self.assertEqual((f['report_a_count'],f['report_b_count'],f['status_contribution'],f['date_contribution'],f['difference']),(3,1,1,1,2))
            # Jan31 canceled row belongs to status contribution only.
            self.assertEqual(f['overlap_count'],0)
        finally:conn.close()

    def test_reverse_date_comparison_supports_negative_difference(self):
        req=request_for(2);req['report_a'],req['report_b']=req['report_b'],req['report_a']
        with case_connection(2) as conn:
            f=calculate(conn,req)['facts'];self.assertEqual(f['difference'],-251)
            self.assertEqual(f['only_in_a'],0);self.assertEqual(f['only_in_b'],251)

    def test_incomplete_model_response_rejected(self):
        p=self.prepared[1]
        response=SimpleNamespace(output_text=json.dumps(p.as_dict()['expected_contract']),
            status='incomplete',id='fake',model='fake',usage=None)
        client=FakeClient([])
        with patch.object(client,'create',return_value=response):
            with self.assertRaises(ModelContractError):generate_answer(client,p)

    def test_every_complete_case_model_contract_path(self):
        for n,p in self.prepared.items():
            with self.subTest(n=n):
                result=generate_answer(FakeClient([json.dumps(p.as_dict()['expected_contract'])]),p)
                self.assertTrue(result['model_contract_validated'])
                self.assertEqual(result['facts'],independent_facts(n))

    def test_zero_difference_does_not_invent_excluded_orders(self):
        req=request_for(1)
        for k in ('report_a','report_b'):
            req[k].update(start_date='2100-01-01',end_date_exclusive='2100-02-01')
        with case_connection(1) as conn:
            p=prepare_investigation(conn,req)
            self.assertEqual(p.as_dict()['evidence']['facts']['difference'],0)
            self.assertIn('Excluded statuses: none.',render_answer(p)['answer'])

if __name__=='__main__':unittest.main(verbosity=2)
