"""Network policy tests; fake Engine, never modifies host firewall."""
import importlib.util
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
spec=importlib.util.spec_from_file_location('network_filter',Path(__file__).resolve().parents[2]/'containers/network_filter.py')
filter=importlib.util.module_from_spec(spec);spec.loader.exec_module(filter)


class FilterContracts(unittest.TestCase):
    def test_policy_permits_only_fixed_ipv4_tcp_and_blocks_dns_before_nat(self):
        text=filter.rules({'version':1,'gateway_ipv4':'172.31.2.3','gateway_port':8080})
        self.assertIn('hook output priority -300; policy drop',text)
        self.assertEqual(text.count(' accept'),2)
        self.assertIn('ip daddr 172.31.2.3 tcp dport 8080 accept',text)
        self.assertNotIn('ip6',text);self.assertNotIn('udp',text)
    def test_destination_injection_loopback_ports_and_unknown_options_refused(self):
        base={'version':1,'gateway_ipv4':'172.31.2.3','gateway_port':8080}
        for change in ({'gateway_ipv4':'127.0.0.1'},{'gateway_ipv4':'1.1.1.1'},{'gateway_ipv4':'172.31.2.3; accept'},
                       {'gateway_port':53},{'gateway_port':True},{'extra':'accept'}):
            with self.assertRaises(ValueError):filter.rules({**base,**change})
    def test_install_uses_fixed_binary_fresh_environment_and_fails_closed(self):
        seen=[]
        def run(argv,**kw):
            seen.append((argv,kw));return type('Result',(),{'returncode':1})()
        with self.assertRaises(ValueError):filter.install({'version':1,'gateway_ipv4':'172.31.2.3','gateway_port':8080},runner=run)
        self.assertEqual(seen[0][0],['/usr/sbin/nft','-f','-']);self.assertEqual(seen[0][1]['env'],{'LANG':'C.UTF-8'})

from factory.executor.network import Networks
from factory.executor.registry import Registry,Held
from factory.executor.identity import configuration_hash
import copy
import tempfile
import time
import uuid
from test_jobs import reference


class BridgeContracts(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.registry=Registry(Path(tmp.name)/'state',str(uuid.uuid4()),'daemon','session')
        ref=reference(self.registry.deployment_id)
        cfg={'image_id':'agent','policy_id':'reviewed','input_artifact_id':str(uuid.uuid4()),'workspace_id':str(uuid.uuid4()),'context_ref':'b'*64}
        deadline=time.time()+100;ref['configuration_hash']=configuration_hash(ref,cfg,deadline)
        self.job=self.registry.register({'contract_version':1,'execution':ref,'configuration':cfg,'deadline':deadline})
        self.calls=[];self.raw=None;self.lose=False
        self.adapter=Networks(self.registry,self.request,gateway_id='a'*64,gateway_port=8080,verify_gateway=lambda id:True)
    def request(self,method,path,body=None,**kw):
        self.calls.append((method,path,body))
        if path=='/networks/create':
            self.raw={**copy.deepcopy(body),'Id':'c'*64,'Containers':{}}
            if self.lose:raise TimeoutError('lost create acknowledgement')
            return 201,{'Id':'c'*64}
        if method=='GET':return 200,copy.deepcopy(self.raw)
        if path.endswith('/connect'):
            self.raw['Containers']['a'*64]={'IPv4Address':'172.31.2.3/24','IPv6Address':''}
            return 204,None
        raise AssertionError('unexpected network route')
    def test_exact_internal_bridge_and_gateway_policy_reused_without_mutation(self):
        self.assertEqual(self.adapter.prepare(self.job),'factory-job-'+self.job['execution']['job_id'])
        self.assertEqual(self.adapter.policy(self.job),{'version':1,'gateway_ipv4':'172.31.2.3','gateway_port':8080})
        self.assertEqual(len([c for c in self.calls if c[0]=='POST']),2)
        self.assertTrue(self.raw['Internal']);self.assertFalse(self.raw['EnableIPv6'])
    def test_lost_creation_ack_never_repeats_network_write(self):
        self.lose=True
        with self.assertRaises(TimeoutError):self.adapter.prepare(self.job)
        with self.assertRaises(Held):self.adapter.prepare(self.job)
        self.assertEqual(len(self.calls),1)
    def test_foreign_endpoints_gateway_changes_and_bridge_changes_hold(self):
        self.adapter.prepare(self.job);original=copy.deepcopy(self.raw)
        for mutate in (lambda n:n.update(Internal=False),lambda n:n['Containers'].update({'f'*64:{}}),
                       lambda n:n['Containers']['a'*64].update(IPv4Address='172.31.2.4/24')):
            self.raw=copy.deepcopy(original);mutate(self.raw)
            with self.assertRaises(Held):self.adapter.prepare(self.job)
    def test_gateway_readiness_failure_has_no_network_effects(self):
        self.adapter.verify_gateway=lambda id:False
        with self.assertRaises(Held):self.adapter.prepare(self.job)
        self.assertEqual(self.calls,[])
