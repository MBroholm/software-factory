"""Fresh Compose startup binds the gateway through read-only exact observations."""
import copy
from pathlib import Path
import tempfile
import unittest
from factory.executor.gateway_identity import resolve_gateway
from factory.executor.preflight import package_identity
from factory.executor.registry import Held


class Transport:
    def __init__(self):
        self.calls = []
        self.info = {'ID': 'fixture-daemon', 'SecurityOptions': ['name=rootless']}
        self.container = {
            'Id': 'a'*64, 'Image': 'sha256:'+'b'*64,
            'Config': {'Labels': {'com.docker.compose.project': 'factory-startup-test',
                                 'com.docker.compose.service': 'model-gateway',
                                 'factory.control-deployment': 'fixture-deployment',
                                 'factory.role': 'model-gateway'}},
            'State': {'Running': True},
            'HostConfig': {'Privileged': False, 'NetworkMode': 'factory-startup-test_model-egress', 'PidMode': ''},
        }
        self.status = 200

    def request(self, method, path, body=None, *, timeout):
        self.calls.append((method, path, body, timeout))
        return self.status, copy.deepcopy(self.info if path == '/info' else self.container)


class GatewayIdentity(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='factory-gateway-identity-')
        self.addCleanup(temporary.cleanup)
        self.transport = Transport()
        self.config = {'deployment_id': 'fixture-deployment', 'daemon_id': 'fixture-daemon',
                       'daemon_session': 'fixture-session', 'engine_socket': '/private/docker.sock',
                       'storage_root': temporary.name, 'gateway_port': 8080,
                       'profiles': {}, 'launch_policies': {},
                       'gateway_container_id': 'compose:factory-startup-test',
                       'gateway_image': 'sha256:'+'b'*64}

    def resolve(self):
        return resolve_gateway(self.config, transport=self.transport)

    def test_exact_instance_resolved_without_mutation_or_admission(self):
        original = copy.deepcopy(self.config)
        resolved = self.resolve()
        self.assertEqual(resolved, {**original, 'gateway_container_id': 'a'*64})
        self.assertEqual(self.config, original)
        self.assertEqual([x[:3] for x in self.transport.calls], [
            ('GET', '/info', None),
            ('GET', '/containers/factory-startup-test-model-gateway-1/json', None)])
        self.assertTrue(all(0 < x[3] <= 2 for x in self.transport.calls))

    def test_volume_backed_gateway_binds_project_instance_and_role(self):
        self.config['gateway_project']='factory-startup-test'
        labels=self.transport.container['Config']['Labels']
        labels.update({'factory.control-deployment':'compose:factory-startup-test','factory.instance':'factory-startup-test'})
        self.assertEqual(self.resolve()['gateway_container_id'],'a'*64)
        for field in ('factory.instance','factory.control-deployment','com.docker.compose.project','com.docker.compose.service'):
            original=labels[field];labels[field]='foreign'
            with self.subTest(field=field),self.assertRaises(Held):self.resolve()
            labels[field]=original

    def test_immutable_identity_does_not_need_discovery(self):
        self.config['gateway_container_id'] = 'a'*64
        self.assertIs(self.resolve(), self.config)
        self.assertEqual(self.transport.calls, [])

    def test_liveness_configuration_can_skip_observation_but_not_selector_validation(self):
        self.assertIs(resolve_gateway(self.config, transport=self.transport, observe=False), self.config)
        self.assertEqual(self.transport.calls, [])
        with self.assertRaises(Held):
            resolve_gateway({**self.config, 'gateway_container_id': 'foreign'}, observe=False)

    def test_selectors_cannot_choose_arbitrary_routes_or_skip_image_pin(self):
        for value in ['gateway', 'compose:../foreign', 'compose:factory?query', 'compose:UPPER', 'compose:', None]:
            with self.subTest(value=value), self.assertRaises(Held):
                resolve_gateway({**self.config, 'gateway_container_id': value}, transport=self.transport)
        with self.assertRaises(Held):
            resolve_gateway({**self.config, 'gateway_image': 'gateway:latest'}, transport=self.transport)
        self.assertEqual(self.transport.calls, [])

    def test_daemon_and_each_ownership_label_are_required(self):
        for key in self.transport.container['Config']['Labels']:
            with self.subTest(label=key):
                original = self.transport.container['Config']['Labels'][key]
                self.transport.container['Config']['Labels'][key] = 'foreign'
                with self.assertRaises(Held):
                    self.resolve()
                self.transport.container['Config']['Labels'][key] = original
        self.transport.info['ID'] = 'foreign'
        with self.assertRaises(Held):
            self.resolve()
        self.transport.info['ID'] = self.config['daemon_id']
        self.transport.info['SecurityOptions'] = []
        with self.assertRaises(Held):
            self.resolve()

    def test_missing_stopped_wrong_image_and_privileged_gateway_refused(self):
        for key, value in [('Id', 'short'), ('Image', 'sha256:'+'c'*64),
                           ('State', {'Running': False}), ('HostConfig', {'Privileged': True})]:
            with self.subTest(field=key):
                original = self.transport.container[key]
                self.transport.container[key] = value
                with self.assertRaises(Held):
                    self.resolve()
                self.transport.container[key] = original
        self.transport.status = 404
        with self.assertRaises(Held):
            self.resolve()

    def test_replacement_changes_native_package_identity(self):
        first = self.resolve()
        self.transport.container['Id'] = 'c'*64
        second = self.resolve()
        self.assertNotEqual(package_identity(first), package_identity(second))

    def test_expired_observation_never_retries_or_writes(self):
        ticks = iter([1.0, 3.1])
        with self.assertRaises(Held):
            resolve_gateway(self.config, transport=self.transport, clock=lambda: next(ticks))
        self.assertEqual(self.transport.calls, [])


if __name__ == '__main__':
    unittest.main()
