"""Backend conflict regression; run from repository root with python -m unittest discover -s backend -p test_backend_conflicts.py -v."""
import unittest
from copy import deepcopy
from unittest.mock import patch, Mock
from types import ModuleType
from backend.main import agent_response, app
from fastapi.testclient import TestClient


def state(a=7469, b=7269):
    args = dict(source_table='orders', same_database_state=True,
                a_start_date='2018-01-01', a_end_date_exclusive='2018-02-01',
                b_start_date='2018-01-01', b_end_date_exclusive='2018-02-01',
                a_status='all', b_status='delivered',
                a_counting_method='COUNT(DISTINCT order_id)',
                b_counting_method='COUNT(DISTINCT order_id)',
                a_reported_count=a, b_reported_count=b)
    return dict(execution_status='completed', execution_errors=[], evidence_status='sufficient',
                report_validation={'valid': True}, report_source='model', final_response='The difference is 200 orders.',
                report_settings={'report_a': {'status':'all','value':a,'start_date':'2018-01-01','end_date_exclusive':'2018-02-01','counting_method':'COUNT(DISTINCT order_id)'},
                                 'report_b': {'status':'delivered','value':b,'start_date':'2018-01-01','end_date_exclusive':'2018-02-01','counting_method':'COUNT(DISTINCT order_id)'}},
                tool_results=[{'tool':'verify_discrepancy','args':args,'result':{'status':'conflicting_evidence'}},
                              {'tool':'check_status_filter','args':{'status':'delivered','start_date':'2018-01-01','end_date':'2018-02-01'},'result':{'all_orders':7269,'filtered_orders':7069,'difference':200}}])


def verified(args, a=7269, b=7069):
    return {'tool':'verify_discrepancy','args':deepcopy(args),'result':{'status':'verified','finding_code':'status_filter','facts':{'report_a_count':a,'report_b_count':b,'difference':a-b}}}


class BackendConflicts(unittest.TestCase):
    def rejected(self, s):
        r = agent_response(s)
        self.assertEqual(r['status'], 'report_not_verified')
        self.assertIsNone(r['most_likely_cause'])
        self.assertTrue(r['tool_results'])
        self.assertNotEqual(r['answer'], s['final_response'])

    def test_same_difference_wrong_totals(self):
        self.rejected(state())

    def test_conflict_missing_args(self):
        s = state(); s['tool_results'][0]['args'] = {}
        self.rejected(s)

    def test_later_verified_wrong_counts_cannot_clear(self):
        s = state(); s['tool_results'].append(verified(s['tool_results'][0]['args']))
        self.rejected(s)

    def test_changed_comparison_cannot_clear(self):
        s = state(); args = deepcopy(s['tool_results'][0]['args']); args.update(a_reported_count=7269,b_reported_count=7069)
        s['tool_results'].append(verified(args)); self.rejected(s)

    def test_failed_retry_cannot_clear(self):
        s = state(7269,7069); item = verified(s['tool_results'][0]['args']); item['error']='simulated'; s['tool_results'].append(item)
        self.rejected(s)

    def test_conflict_after_verified(self):
        s = state(7269,7069); s['tool_results'].insert(0, verified(s['tool_results'][0]['args'])); self.rejected(s)

    def test_exact_later_verification_resolves(self):
        s = state(7269,7069); s['tool_results'].append(verified(s['tool_results'][0]['args']))
        self.assertEqual(agent_response(s)['status'],'answered')

    def test_primary_still_accepted(self):
        s = state(7269,7069); s['tool_results'][0]=verified(s['tool_results'][0]['args'])
        self.assertEqual(agent_response(s)['status'],'answered')

    def test_basic_still_accepted(self):
        s = state(74,34); s['report_settings']['report_a']['status']='shipped'; s['report_settings']['report_b']['status']='canceled'
        s['tool_results'][0]['result']['status']='unsupported_comparison'
        s['tool_results'][0]['args'].update(a_status='shipped',b_status='canceled')
        s['tool_results'][1]['args']['status']='shipped'; s['tool_results'][1]['result'].update(filtered_orders=74,difference=7195,excluded_by_status={'canceled':34,'delivered':7069})
        r=agent_response(s); self.assertEqual(r['status'],'answered'); self.assertEqual(r['most_likely_cause'],'status_filter')

    def test_invalid_report_still_rejected(self):
        s=state(7269,7069); s['tool_results'][0]=verified(s['tool_results'][0]['args']); s['report_validation']['valid']=False; self.rejected(s)

    def test_http_conflict(self):
        payload=dict(user_problem='Investigate discrepancy',report_a='7469 orders',report_b='7269 orders',data_source='orders')
        # Patch the module imported inside the endpoint, without Gemini calls.
        graph = ModuleType('agent.graph')
        graph.run_agent = Mock(return_value=state())
        with patch.dict('os.environ', {'GOOGLE_API_KEY':'test-only'}), patch.dict('sys.modules', {'agent.graph':graph}):
            with TestClient(app) as client:
                response=client.post('/api/investigate',json=payload)
        self.assertEqual(response.status_code,200); self.assertEqual(response.json()['status'],'report_not_verified'); self.assertIsNone(response.json()['most_likely_cause'])

if __name__ == '__main__': unittest.main()
