"""Workflow binding accepts edited graphs while rejecting conflicting runtime state."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.setup.n8n_binding import control_table,workflow_binding,KINDS


class Binding(unittest.TestCase):
    def setUp(self):
        self.expected={k:{'name':'Factory '+k.title(),'nodes':[{'id':k}], 'connections':{},'settings':{}} for k in KINDS}
        self.saved={'table':{'id':'table123','projectId':'project'},'writers':[],
                    'rows':[{'key':'global','busy':0,'execution_id':'','started_at':''}],
                    'workflows':[{'id':k+'123','name':'Factory '+k.title(),'active':False,'activeVersionId':None,
                                  **{f:json.dumps(g[f]) for f in ('nodes','connections','settings')}} for k,g in self.expected.items()]}

    def test_exact_manual_import_binds_and_repeats_without_mutation(self):
        original=copy.deepcopy(self.saved)
        result=workflow_binding({},'table123',self.saved)
        self.assertEqual(result['workflow_ids'],{k:k+'123' for k in KINDS})
        self.assertEqual(workflow_binding(result,'table123',self.saved),result)
        self.assertEqual(self.saved,original)

    def test_active_or_duplicate_import_busy_guard_and_writers_rejected(self):
        for change in ('active','published','duplicate','busy','writers','table'):
            with self.subTest(change=change):
                saved=copy.deepcopy(self.saved)
                if change=='active':saved['workflows'][0]['active']=True
                elif change=='published':saved['workflows'][0]['activeVersionId']='version'
                elif change=='duplicate':saved['workflows'][1]['name']='Factory Refine'
                elif change=='busy':saved['rows'][0]['busy']=1
                elif change=='writers':saved['writers']=[{'id':'running'}]
                else:saved['table']['id']='other'
                with self.assertRaises(ValueError):workflow_binding({},'table123',saved)

    def test_existing_targets_cannot_be_rebound(self):
        for deployment in ({'workflow_ids':{}},{'project_id':'other'}):
            with self.assertRaises(ValueError):workflow_binding(deployment,'table123',self.saved)
        for value in ('','bad-id',"x'; DROP TABLE x"):
            with self.assertRaises(ValueError):control_table({'FACTORY_CONTROL_TABLE_ID':value},{})
        with self.assertRaises(ValueError):control_table({'FACTORY_CONTROL_TABLE_ID':'table123'},{'control_table_id':'other'})

    def test_edited_workflow_contents_need_no_source_or_commit_verification(self):
        self.saved['workflows'][0].update(nodes='edited locally',settings={'custom':True})
        result=workflow_binding({},'table123',self.saved)
        self.assertEqual(result['workflow_ids']['refine'],'refine123')
        for workflow in self.saved['workflows']:
            for field in ('nodes','connections','settings'):workflow.pop(field,None)
        self.assertEqual(workflow_binding({},'table123',self.saved),result)


if __name__=='__main__':unittest.main()
