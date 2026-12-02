"""Pure supervisor controls; never drops host identity or signals host PIDs."""
import copy
from pathlib import Path
import sys
import unittest
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.containers.supervisor import Deadline,validate_context,payload_environment,run


class SupervisorPolicy(unittest.TestCase):
    def setUp(self):
        self.wall=1000.;self.mono=100.
        self.context={'version':1,'execution':{'job_id':str(uuid.uuid4()),'attempt_id':str(uuid.uuid4()),'deployment_id':str(uuid.uuid4()),
            'generation':1,'stage':'verification','configuration_hash':'a'*64},'deadline':1100.,'stage_deadline':1080.,
            'maximum_duration':80.,'stage_monotonic_deadline':180.,'useful_monotonic_deadline':190.,'boot_id':'fixture-boot',
            'profile_hash':'b'*64,'output_bytes':1048576,'command':['/usr/local/bin/python','-I','/opt/factory/harness.py'],'environment':{'CI':'1'}}
    def timer(self,context=None,boot='fixture-boot'):
        return Deadline(context or self.context,wall=lambda:self.wall,monotonic=lambda:self.mono,boot_id=boot)
    def test_original_monotonic_and_stage_limits_are_never_reset(self):
        timer=self.timer();self.assertIsNone(timer.reason())
        self.wall=1050;self.mono=150
        restarted=self.timer();self.assertAlmostEqual(restarted.end,179.9)
        self.wall=1080;self.mono=180
        self.assertEqual(timer.reason(),'deadline');self.assertEqual(restarted.reason(),'deadline')
    def test_clock_rollback_jump_or_boot_change_fails_closed(self):
        timer=self.timer();self.wall=990;self.mono=101
        self.assertEqual(timer.reason(),'clock_uncertainty')
        with self.assertRaises(ValueError):self.timer(boot='other-boot')
    def test_context_cannot_change_identity_uid_environment_or_paths(self):
        self.assertEqual(validate_context(self.context)['execution'],self.context['execution'])
        for key,value in [('uid',0),('command',['sh','-c','evil']),('maximum_duration',1801),('output_bytes',True),
            ('environment',{'LD_PRELOAD':'/workspace/evil.so'}),('environment',{'GITHUB_TOKEN':'secret'}),('cwd','/root')]:
            bad=copy.deepcopy(self.context);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_context(bad)
    def test_child_environment_is_fresh_and_host_authentication_is_not_inherited(self):
        env=payload_environment(self.context)
        self.assertEqual(env,{'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':'/home/payload','LANG':'C.UTF-8','CI':'1'})
        self.assertNotIn('CODEX_HOME',env)
    def test_run_refuses_to_signal_or_drop_identity_outside_pid_one(self):
        with self.assertRaises(ValueError):run(self.context)


if __name__=='__main__':unittest.main()
