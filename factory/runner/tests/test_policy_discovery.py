"""Policy discovery does not weaken immutable reservation policy checks."""
from pathlib import Path
import tempfile
import unittest
from support import ASGIClient, payload
from factory_runner.api import create_app
from factory_runner.contracts import attempt_uuid
from factory_runner.ledger import Ledger


class PolicyDiscovery(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.ledger=Ledger(Path(temp.name)/'ledger')
        self.models={'a'*64};self.headers={'Authorization':'Bearer '+'x'*32}
        self.client=ASGIClient(create_app(self.ledger,'x'*32,'test/fixture',7,self.models,ready=lambda:True))

    def test_authenticated_discovery_returns_only_current_public_identity(self):
        self.assertEqual(self.client.request('GET','/v2/policy').status_code,401)
        r=self.client.request('GET','/v2/policy',headers=self.headers)
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json(),{'protocol_version':2,'repository':'test/fixture','owner_id':7,'policy_hash':'a'*64})
        self.models.clear();self.models.add('b'*64)
        self.assertEqual(self.client.request('GET','/v2/policy',headers=self.headers).json()['policy_hash'],'b'*64)

    def test_missing_ambiguous_or_malformed_policy_has_no_fallback(self):
        for models in (set(),{'a'*64,'b'*64},{'invalid'},{123}):
            self.models.clear();self.models.update(models)
            self.assertEqual(self.client.request('GET','/v2/policy',headers=self.headers).status_code,503)

    def test_policy_change_between_discovery_and_reservation_is_rejected(self):
        p=payload();p['model_config']=self.client.request('GET','/v2/policy',headers=self.headers).json()['policy_hash']
        id=attempt_uuid(p);self.models.clear();self.models.add('b'*64)
        r=self.client.request('PUT','/v2/attempts/'+id+'/reservation',json=p,headers=self.headers)
        self.assertEqual(r.status_code,422)
        self.assertIsNone(self.ledger.slot()['attempt_id'])
        self.assertEqual(p['model_config'],'a'*64)

    def test_reserved_attempt_cannot_be_rewritten_with_a_new_policy(self):
        p=payload();p['model_config']='a'*64;id=attempt_uuid(p)
        self.assertEqual(self.client.request('PUT','/v2/attempts/'+id+'/reservation',json=p,headers=self.headers).status_code,201)
        self.models.clear();self.models.add('b'*64);p['model_config']='b'*64
        self.assertEqual(self.client.request('PUT','/v2/attempts/'+id+'/reservation',json=p,headers=self.headers).status_code,409)
        self.assertEqual(self.ledger.get(id)['payload']['model_config'],'a'*64)
