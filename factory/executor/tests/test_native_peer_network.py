"""Positive controls must not expand the gateway's network membership."""
import unittest
from types import SimpleNamespace
from factory.executor.native_issuer import NativeReceiptIssuer
from factory.executor.registry import Held

class PeerNetwork(unittest.TestCase):
    def fixture(self):
        name='factory-advanced-test-mvp_model-egress'
        self.gateway={'Config':{'Labels':{'com.docker.compose.project':'factory-advanced-test-mvp'}},'NetworkSettings':{'Networks':{name:{}}}}
        self.network={'Driver':'bridge','Internal':False,'Labels':{'com.docker.compose.project':'factory-advanced-test-mvp','com.docker.compose.network':'model-egress'},'Containers':{'gateway':{},'canary':{}}}
        self.peer={'Id':'canary','HostConfig':{'NetworkMode':name},'NetworkSettings':{'Networks':{name:{'IPAddress':'172.22.0.4'}}}}
        issuer=NativeReceiptIssuer.__new__(NativeReceiptIssuer);issuer.config={'gateway_container_id':'gateway'}
        issuer.runtime=SimpleNamespace(transport=SimpleNamespace(request=lambda method,path:(200,self.network if path.startswith('/networks/') else self.gateway)))
        return issuer
    def test_existing_model_network_is_accepted(self):
        issuer=self.fixture();self.assertEqual(issuer._peer_address(self.peer),'172.22.0.4')
    def test_control_network_or_new_gateway_network_is_refused(self):
        issuer=self.fixture();self.network['Labels']['com.docker.compose.network']='control'
        with self.assertRaises(Held):issuer._peer_address(self.peer)
        self.network['Labels']['com.docker.compose.network']='model-egress';self.gateway['NetworkSettings']['Networks']={}
        with self.assertRaises(Held):issuer._peer_address(self.peer)

    def test_exact_operational_gateway_network_is_accepted_but_foreign_deployment_is_not(self):
        issuer=self.fixture();project='software-factory-operational'
        self.gateway['Config']['Labels']={'com.docker.compose.project':project,'factory.target':'operational',
            'factory.role':'model-gateway','factory.repository':'MBroholm/software-factory','factory.control-deployment':'owner-deployment'}
        self.network['Labels']['com.docker.compose.project']=project
        issuer.config['deployment_id']='owner-deployment'
        self.assertEqual(issuer._peer_address(self.peer),'172.22.0.4')
        issuer.config['deployment_id']='foreign'
        with self.assertRaises(Held):issuer._peer_address(self.peer)
        issuer.config['deployment_id']='owner-deployment';self.gateway['Config']['Labels']['factory.repository']='another/repository'
        with self.assertRaises(Held):issuer._peer_address(self.peer)
