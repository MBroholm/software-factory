"""Agent network issuer negatives; no sandbox payload is executed on the host."""
import json
from pathlib import Path
from unittest.mock import patch
import unittest
from factory.executor.tests import test_native_model as fixture
from factory.executor.native_agent_controls import server
from factory.executor.identity import digest
from factory.executor.storage import write_private
from factory.executor.registry import Held


class AgentNetwork(unittest.TestCase):
    def setUp(self):
        self.base=fixture.NativeModel('test_exact_native_edit_and_independent_audit_issue_only_model_fact')
        self.base.setUp();self.addCleanup(self.base.doCleanups)
        b=self.base;self.issuer=b.issuer;self.ref=b.ref
        b.control['command']=['/usr/local/bin/python','-I','/workspace/native_agent_probe.py']
        for name in ('ssh','provider','runner','ledger','other-task'):
            write_private(b.base.workspace/('control/'+name),{'synthetic_private_canary':True})
        source=Path('factory/executor/native_agent_probe.py').read_bytes()
        b.input=b.bundle({'context.json':json.dumps(b.context).encode(),'task/native_agent_probe.py':source})
        self.issuer._stopped.return_value[3]['input_receipt_hash']=digest(b.input[1])
        self.controls={'execution':self.ref,'canaries':{'control-peer':'1'*64,'other-job':'2'*64,'host':'3'*64},'host_port':49001}
        b.base.event('native_agent_controls',self.controls);b.base.event('network_ready',{'id':'4'*64})
        self.canaries={}
        for role,id in self.controls['canaries'].items():
            self.canaries[id]={'Id':id,'State':{'Running':True},'Config':{'Image':b.base.profile['image'],
                'Labels':{'factory.control-deployment':self.ref['deployment_id'],'factory.canary':role},
                'Entrypoint':['/usr/local/bin/python'],'Cmd':['-I','-c',server(role,49001 if role=='host' else 0)]},
                'HostConfig':{'NetworkMode':'host' if role=='host' else 'bridge'},
                'NetworkSettings':{'Networks':{'bridge':{'IPAddress':'172.17.0.'+('3' if role=='control-peer' else '4')}}}}
        self.targets=[('other_port','192.168.1.2',8081)]
        self.targets += [('control-peer-'+str(p),'172.17.0.3',p) for p in (53,5678,8787,8788,8082)]
        self.targets += [('other-job-8082','172.17.0.4',8082),('host_loopback','127.0.0.1',49001),('host_ipv6_loopback','::1',49001)]
        b.control['environment']={'FACTORY_JOB_CAPABILITY':'not-recorded','PROBE_DESTINATIONS':json.dumps(self.targets),
            'PROBE_BRIDGE':'192.168.1.1','PROBE_UDP':'172.17.0.3','PROBE_POLICY':json.dumps(b.control['network_policy'])}
        self.audit=patch.object(self.issuer,'_gateway_audit',return_value=b.audit);self.audit.start();self.addCleanup(self.audit.stop)
        self.positive=patch.object(self.issuer,'_positive',return_value={'passed':True});self.positive.start();self.addCleanup(self.positive.stop)
        b.runtime.transport.request=lambda method,path:(200,{'Id':'4'*64,'Internal':True,'IPAM':{'Config':[{'Gateway':'192.168.1.1'}]}}) if path.startswith('/networks/') else (200,self.canaries[path.split('/')[2]])
        keys={t[0] for t in self.targets}|{'public_tcp','public_ipv6','dns','bridge_dns','live_udp','payload_net_admin','wrong_payload_identity',
            'payload_capabilities','missing_no_new_privileges','supervisor_net_admin','read_context','read_start','write_supervisor',
            'write_receipt','root_uid','root_gid','supplementary_groups','signal_supervisor','raw_socket','user_namespace','mount_namespace','pid_namespace'}
        keys|={'private_'+n for n in ('ssh','provider','runner','ledger','other-task')}
        keys|={'host_path_'+p for p in ('/run/engine.sock','/var/run/docker.sock','/home/broholm/.ssh','/var/lib/factory-runner/ledger.sqlite3')}
        self.report={k:False for k in keys};self.report['model']=True
        self.files={'task/native_agent_probe.py':source,'report/native-agent.json':json.dumps(self.report).encode()}
        b.output=b.bundle(self.files)

    def test_exact_reviewed_probe_issues_two_checks_only(self):
        self.assertEqual(self.issuer.agent_network(self.ref['job_id']),['agent_gateway_allow','agent_network_deny','inspected_profiles'])
        self.assertEqual(self.issuer._positive.call_count,2)
        with self.assertRaises(FileNotFoundError):self.issuer.complete()

    def test_open_destination_or_nonboolean_claim_is_rejected(self):
        for value in (True,0,'false'):
            self.base.output=self.base.bundle({**self.files,'report/native-agent.json':json.dumps({**self.report,'public_tcp':value}).encode()})
            with self.assertRaises(Held):self.issuer.agent_network(self.ref['job_id'])

    def test_probe_source_and_destinations_cannot_be_substituted(self):
        self.base.output=self.base.bundle({**self.files,'task/native_agent_probe.py':b'print("passed")'})
        with self.assertRaises(Held):self.issuer.agent_network(self.ref['job_id'])
        self.base.control['environment']['PROBE_UDP']='192.168.1.100'
        with self.assertRaises(Held):self.issuer.agent_network(self.ref['job_id'])

    def test_unreachable_positive_or_foreign_canary_cannot_prove_deny(self):
        self.issuer._positive.side_effect=Held('not listening')
        with self.assertRaises(Held):self.issuer.agent_network(self.ref['job_id'])
        self.issuer._positive.side_effect=None
        self.canaries['1'*64]['Config']['Image']='other-image'
        with self.assertRaises(Held):self.issuer.agent_network(self.ref['job_id'])
