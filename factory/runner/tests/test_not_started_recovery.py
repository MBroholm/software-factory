"""Owner no-create recovery against real SQLite, source verifier and broker policy."""
import copy
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
import uuid
from support import Clock
from test_broker_policy import World
from factory_runner.broker_policy import BrokerPolicy
from factory_runner.github_broker import Broker
from factory_runner.ledger import Ledger, Conflict
from factory_runner.contracts import attempt_uuid
from factory_runner.questions import metadata
from factory_runner.results import advanced_result, stuck

MODULE = runpy.run_path('factory/scripts/recover-not-started.py')
recover = MODULE['recover']


class Client:
    def __init__(self, clock, ref):
        self.clock = clock
        self.calls = []
        self.inventory = {'inventory_verified':True,'quiescent':True,'deployment_id':ref['deployment_id'],
                          'daemon_id':'fixture-daemon','daemon_session':'fixture-session'}
        self.job = {'execution':ref,'state':'not_started','container_id':None,'not_started_proof':{
            'kind':'container-create-not-issued','execution':ref,'daemon_id':'fixture-daemon',
            'daemon_session':'fixture-session','registration_hash':'a'*64,'observed_containers':[],
            'checked_at':clock()}}
    def recovery(self):
        return copy.deepcopy(self.inventory)
    def _call(self, method, path, body, deadline):
        self.calls.append((method,path))
        assert method == 'GET'
        return copy.deepcopy(self.job)


class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = subprocess.check_output([shutil.which('node'),'-e',
            "const f=require('./factory/tests/check-attempt-protocol.cjs');console.log('DATA:'+JSON.stringify({issue:f.issue,comment:f.comment,events:f.events,payload:f.input.payload}));"],timeout=10).decode()
        cls.fixture = json.loads(raw.rsplit('DATA:',1)[1])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.clock = Clock();self.ledger = Ledger(Path(tmp.name)/'db',self.clock)
        self.p = copy.deepcopy(self.fixture['payload']);self.p['contract_version'] = 2
        self.id = attempt_uuid(self.p)
        self.ledger.reserve(self.id,self.p)
        self.ledger.accept(self.id,{'generation':1,'building':{'issue_number':23,'state':'Building',
            'source_digest':self.p['source']['source_digest'],'marker_comment_id':77}})
        self.ledger.claim_dispatch(self.id);self.ledger.claim_advanced_worker(self.id)
        self.ref = {'job_id':str(uuid.uuid4()),'deployment_id':str(uuid.uuid4()),'attempt_id':self.id,
                    'generation':1,'stage':'agent','configuration_hash':'b'*64}
        self.ledger.phase(self.id,'agent_running',execution=self.ref)
        result = advanced_result(stuck('UnknownExecution: create never issued'),self.id,None,None,None,[],False,False,None,source=self.p['source'])
        self.ledger.phase(self.id,'awaiting_stop');self.ledger.finish(self.id,result)
        self.ledger.hold(self.id,'advanced execution ownership or stopped proof unknown')
        self.world = World();self.world.issue = {**copy.deepcopy(self.fixture['issue']),'labels':[{'name':'Building'}]}
        a = self.ledger.get(self.id)
        body = '<!-- factory:attempt:v3 '+json.dumps(metadata(a),separators=(',',':'))+' -->\nExisting attempt'
        self.world.comments = [copy.deepcopy(self.fixture['comment']),{'id':77,'user':{'id':self.p['owner_author_id']},
            'body':body,'created_at':'2026-11-27T11:00:00Z','updated_at':'2026-11-27T11:00:00Z'}]
        self.world.events = copy.deepcopy(self.fixture['events'])+[{'id':43,'event':'unlabeled',
            'label':{'name':'Approved'},'actor':{'id':self.p['owner_author_id']},'created_at':'2026-11-27T10:30:00Z'}]
        self.policy = BrokerPolicy(self.ledger,self.p['repository'],self.p['owner_author_id'],self.world,
            script=str(Path('factory/scripts/broker-policy.cjs').resolve()),node=shutil.which('node'))
        self.broker = Broker(self.ledger,self.p['repository'],self.p['owner_author_id'],self.world,
            authorize=self.policy,write_ready=lambda:True)
        for kind,content,external in [('building',{'state':'Building'},{'issue_number':23,'state':'Building'}),
                                      ('attempt',{'body':body},{'comment_id':77})]:
            self.ledger.effect(self.id,kind,{'phase':'intent','content':content,'external':None})
            self.ledger.effect(self.id,kind,{'phase':'confirmed','content':content,'external':external})
        self.client = Client(self.clock,self.ref)
        self.meta = {'writers':[],'workflows':[{'active':False,'activeVersionId':None} for _ in range(4)],
                     'rows':[{'key':'global','busy':0}]}
        from factory_runner.lifecycle import pause
        pause(self.ledger)
        self.before = self.ledger.get(self.id)

    def call(self, apply=False):
        return recover(self.ledger,self.client,self.policy,self.broker,self.meta,self.id,'Owner reviewed no-create proof',apply)

    def test_readonly_and_explicit_recovery_publish_failure_preserving_original_registration(self):
        self.assertFalse(self.call()['applied'])
        self.assertEqual(self.ledger.get(self.id),self.before)
        self.assertEqual(self.world.writes,[])
        report = self.call(True)
        self.assertTrue(report['slot_released'])
        a = self.ledger.get(self.id)
        self.assertEqual(a['status'],'released')
        self.assertEqual(a['result']['outcome'],'stuck')
        self.assertTrue(a['result']['not_dispatched'])
        self.assertIsNone(a['result']['stopped_proof'])
        self.assertEqual(a['executions'],[])
        self.assertIsNone(self.ledger.slot()['attempt_id'])
        self.assertEqual([l['name'] for l in self.world.issue['labels']],['Stuck'])
        self.assertEqual(len(self.world.writes),3)
        history = self.ledger.advanced_history('not_started_recovery',self.id)[0]['body']
        self.assertEqual(history['registered_execution'],self.ref)
        self.assertEqual(history['previous_result'],self.before['result'])
        self.assertEqual(history['not_started_proof'],self.client.job['not_started_proof'])
        self.assertTrue(any(e['body']['executions']==[self.ref] for e in self.ledger.advanced_history('execution',self.id)))
        with self.ledger.connect() as c:
            self.assertEqual(c.execute('SELECT paused FROM control WHERE id=1').fetchone()[0],1)
        with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(len(self.world.writes),3)
        self.assertTrue(all(method=='GET' for method,path in self.client.calls))

    def test_lost_failure_comment_acknowledgement_keeps_slot_and_never_reposts(self):
        request = self.world.request
        def lost(method, path, body=None):
            value = request(method, path, body)
            if method == 'POST' and path.endswith('/comments'):
                raise TimeoutError('Lost response after confirmed external effect')
            return value
        self.world.request = lost
        with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(len(self.world.writes),1)
        self.assertEqual(self.ledger.slot()['attempt_id'],self.id)
        a=self.ledger.get(self.id)
        self.assertEqual(a['status'],'terminal')
        self.assertEqual(a['result']['outcome'],'stuck')
        self.assertEqual(next(e for e in a['effects'] if e['kind']=='comment')['status'],'pending')
        self.assertEqual(len(self.ledger.advanced_history('not_started_recovery',self.id)),1)
        with self.assertRaises(Conflict):self.call(True)
        self.assertEqual(len(self.world.writes),1)

    def test_refuses_live_uncertain_foreign_or_missing_evidence(self):
        for change in ('running','container','missing','foreign','daemon','future','inventory'):
            with self.subTest(change=change):
                original = copy.deepcopy(self.client.job);inventory = copy.deepcopy(self.client.inventory)
                if change=='running':self.client.job['state']='running'
                if change=='container':self.client.job['container_id']='c'*64
                if change=='missing':self.client.job.pop('not_started_proof')
                if change=='foreign':self.client.job['not_started_proof']['execution']['attempt_id']=str(uuid.uuid4())
                if change=='daemon':self.client.job['not_started_proof']['daemon_id']='changed'
                if change=='future':self.client.job['not_started_proof']['checked_at']=self.clock()+10
                if change=='inventory':self.client.inventory['quiescent']=False
                with self.assertRaises(Conflict):self.call(True)
                self.assertEqual(self.ledger.get(self.id),self.before)
                self.assertEqual(self.world.writes,[])
                self.client.job=original;self.client.inventory=inventory

    def test_refuses_active_workflows_writers_or_changed_source(self):
        for change in ('active','writer','guard','source'):
            with self.subTest(change=change):
                original=copy.deepcopy(self.meta);body=self.world.issue['body']
                if change=='active':self.meta['workflows'][0]['active']=True
                if change=='writer':self.meta['writers']=[{'id':1}]
                if change=='guard':self.meta['rows'][0]['busy']=1
                if change=='source':self.world.issue['body']='Different scope'
                with self.assertRaises((Conflict,ValueError)):self.call(True)
                self.assertEqual(self.ledger.get(self.id),self.before)
                self.assertEqual(self.world.writes,[])
                self.meta=original;self.world.issue['body']=body
