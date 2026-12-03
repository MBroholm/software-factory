"""Pure argv policy; no coding/model request or host-home creation."""
import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('agent_launcher',Path(__file__).resolve().parents[2]/'containers/agent_launcher.py')
launcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(launcher)


class AgentLauncherContracts(unittest.TestCase):
    def test_fixed_model_provider_paths_and_fresh_configuration_flags(self):
        argv=launcher.command('172.31.2.3',8080);joined=' '.join(argv)
        for text in ('--ignore-user-config','--ignore-rules','--ephemeral','gpt-6.1-sol','http://172.31.2.3:8080/v1','FACTORY_JOB_CAPABILITY','/opt/factory/agent-result.json'):
            self.assertIn(text,joined)
        self.assertEqual(argv[0],'/usr/local/bin/codex');self.assertEqual(argv[-1],'-')
        self.assertNotIn('login',joined);self.assertNotIn('refresh',joined)
    def test_untrusted_destination_or_low_port_is_rejected(self):
        for address,port in [('127.0.0.1',8080),('example.invalid',8080),('1.1.1.1',8080),('172.31.2.3',53)]:
            with self.assertRaises(ValueError):launcher.command(address,port)
