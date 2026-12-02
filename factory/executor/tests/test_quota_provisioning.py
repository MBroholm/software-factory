"""Owner slot-addition plans preserve existing, including unresolved, slots."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('quota_provisioner',Path('factory/scripts/provision-test-quota.py'))
provision=importlib.util.module_from_spec(spec);spec.loader.exec_module(provision)


class QuotaAddition(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup);self.root=Path(temporary.name)
        (self.root/'.pool').mkdir(mode=0o700)
        self.record={'storage_root':str(self.root),'uid':os.getuid(),'deployment_id':'synthetic','owner':'fixture'}
        self.marker={'deployment_id':'synthetic','slots':{'slot-0008':{'retained':'unchanged'}}}
        self.write('.provisioning.json',{'plan':self.record});self.write('.deployment.json',self.marker)
    def write(self,name,value):
        path=self.root/name;path.write_text(json.dumps(value));path.chmod(0o600)

    def test_readonly_plan_adds_next_slot_without_touching_original_files(self):
        original=(self.root/'.deployment.json').read_bytes()
        plan,marker=provision.added_slot_plan(self.record)
        self.assertEqual(plan['slot'],'slot-0009');self.assertFalse(plan['releases_held_jobs'])
        self.assertEqual(marker,self.marker);self.assertEqual((self.root/'.deployment.json').read_bytes(),original)
        self.assertEqual(list((self.root/'.pool').iterdir()),[])

    def test_changed_original_or_partial_addition_is_held(self):
        (self.root/'.pool/slot-0009').mkdir()
        with self.assertRaises(ValueError):provision.added_slot_plan(self.record)
        (self.root/'.pool/slot-0009').rmdir()
        self.write('.provisioning.json',{'plan':{**self.record,'owner':'other'}})
        with self.assertRaises(ValueError):provision.added_slot_plan(self.record)

    def test_apply_still_requires_owner_sudo(self):
        with patch.object(provision.os,'geteuid',return_value=1000):
            with self.assertRaisesRegex(ValueError,'owner-run sudo'):provision.add_slot(self.record)

    def test_mount_check_requests_explicit_json_list_mode(self):
        calls=[]
        def run(name,*args):
            calls.append((name,*args))
            if name=='findmnt':return json.dumps({'filesystems':[{'target':str(self.root),'fstype':'btrfs','source':'/dev/loop7'}]})
            self.assertEqual(args,('--list','--json','--output','NAME','--associated','/original/filesystem.img'))
            return '{"loopdevices":[{"name":"/dev/loop7"}]}'
        provision.verify_original_mount({**self.record,'image':'/original/filesystem.img'},run)
        self.assertEqual(len(calls),2)

    def test_wrong_loop_device_and_empty_association_remain_rejected(self):
        for loops in ([],[{'name':'/dev/loop8'}]):
            def run(name,*args):
                if name=='findmnt':return json.dumps({'filesystems':[{'target':str(self.root),'fstype':'btrfs','source':'/dev/loop7'}]})
                return json.dumps({'loopdevices':loops})
            with self.assertRaisesRegex(ValueError,'exact original loop-backed'):
                provision.verify_original_mount({**self.record,'image':'/original/filesystem.img'},run)

    def test_installed_losetup_json_with_unassociated_file(self):
        import shutil,subprocess
        binary=shutil.which('losetup')
        if binary is None:self.skipTest('losetup unavailable')
        path=self.root/'unassociated.img';path.touch()
        result=subprocess.check_output([binary,'--list','--json','--output','NAME','--associated',str(path)],stderr=subprocess.PIPE,timeout=5)
        self.assertEqual(json.loads(result)['loopdevices'],[])
