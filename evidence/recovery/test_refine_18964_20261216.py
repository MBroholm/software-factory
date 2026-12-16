import copy,runpy,unittest
from pathlib import Path
m=runpy.run_path(str(Path(__file__).with_name('refine-18964-20261216.py')))
validate=m['validate'];source_hash=m['source_hash']
class Recovery(unittest.TestCase):
 def setUp(self):
  self.snapshot={'issue':{'number':57,'state':'open','title':'Example','body':'Task','labels':[{'name':'Refining'}]},'comments':[]}
  self.metadata={'workflows':[{'active':False,'activeVersionId':None} for _ in range(4)],'active':[],'failure':{'id':18964,'status':'error','last':'Evaluate generation attempt','error':'Gemini HTTP 503 UNAVAILABLE after 3 attempts; retries exhausted; retain guard [line 41]','nodes':['Gemini generateContent','Evaluate generation attempt']},'guard':[{'key':'global','busy':1,'execution_id':'18964','issue_number':57}]}
  self.slot={'attempt_id':None,'hold_reason':None};self.lease={'owner':'refine:18964','state':'active'};self.guard={'kind':'refine','plan':{'original_state':'Ideas'},'source_digest':source_hash(self.snapshot)}
  self.receipts=[{'request_id':op,'operation':op,'state':'confirmed','effect':{'guard_execution_id':'refine:18964'},'arguments':{'issue_number':57,'from_state':'Ideas','to_state':'Refining'}} for op in ('add_state','remove_state')]
 def check(self):return validate(self.metadata,self.slot,self.lease,self.guard,self.snapshot,self.receipts)
 def test_exact_failed_unpublished_run_is_recoverable(self):self.assertTrue(self.check()['verified'])
 def test_running_execution_or_active_workflow_refused(self):
  for field in ('running','writers','published'):
   self.setUp()
   if field=='running':self.metadata['failure']['status']='running'
   elif field=='writers':self.metadata['active']=[{'id':1}]
   else:self.metadata['workflows'][0]['active']=True
   with self.assertRaises(ValueError):self.check()
 def test_foreign_guard_or_coding_owner_refused(self):
  for field in ('guard','lease','slot'):
   self.setUp()
   if field=='guard':self.metadata['guard'][0]['execution_id']='999'
   elif field=='lease':self.lease['owner']='refine:999'
   else:self.slot['attempt_id']='owned'
   with self.assertRaises(ValueError):self.check()
 def test_published_output_or_changed_source_refused(self):
  for field in ('node','comment','source'):
   self.setUp()
   if field=='node':self.metadata['failure']['nodes'].append('Validate and render')
   elif field=='comment':self.snapshot['comments']=[{'body':'published'}]
   else:self.snapshot['issue']['body']='Changed'
   with self.assertRaises(ValueError):self.check()
 def test_uncertain_or_additional_effect_refused(self):
  for field in ('unknown','extra'):
   self.setUp()
   if field=='unknown':self.receipts[0]['state']='unknown'
   else:self.receipts.append(copy.deepcopy(self.receipts[0]))
   with self.assertRaises(ValueError):self.check()
if __name__=='__main__':unittest.main()
