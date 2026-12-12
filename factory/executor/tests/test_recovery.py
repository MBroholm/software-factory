"""Explicit remount recovery preserves history and refuses changed/occupied storage."""
import copy
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from factory.setup import recovery as r


@contextmanager
def database(path):
    connection=sqlite3.connect(path)
    try:
        with connection:yield connection
    finally:connection.close()


class StorageRecovery(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name)/'workspaces';self.root.mkdir(mode=0o700)
        (self.root/'.pool').mkdir(mode=0o700)
        self.slot=self.root/'.pool/slot-0001';self.slot.mkdir(mode=0o700)
        self.marker={'version':1,'deployment_id':'fixture','slots':{'slot-0001':{
            'device':self.slot.stat().st_dev+1,'inode':self.slot.stat().st_ino,
            'driver':'btrfs-qgroup','quota_id':'0/256','limit_bytes':1024,'owner_receipt_hash':'a'*64}}}
        self.write('.deployment.json',self.marker)
        self.write('.provisioning.json',{'plan':{'deployment_id':'fixture','uid':os.getuid(),
            'storage_root':str(self.root),'image':str(self.root.parent/'filesystem.img')}})
        self.calls=[]
    def write(self,name,value):
        p=self.root/name;p.write_text(json.dumps(value));p.chmod(0o600)
    def command(self,argv):
        self.calls.append(argv)
        if argv[0]=='btrfs':return '256\n'
        self.assertIn('quota_probe.py',str(argv[2]))
        return json.dumps({'quota_denial':'EDQUOT','limit_bytes':1024,'written_bytes':1024})

    def test_device_only_change_is_readonly_plannable_then_audited_and_idempotent(self):
        original=(self.root/'.deployment.json').read_bytes()
        _,changed=r.validate_slots(self.root,'fixture',self.command)
        self.assertEqual(changed,['slot-0001']);self.assertEqual((self.root/'.deployment.json').read_bytes(),original)
        result=r.rebind_slots(self.root,'fixture','explicit fixture recovery',self.command)
        after=json.loads((self.root/'.deployment.json').read_bytes());audit=json.loads(Path(result['audit']).read_bytes())
        self.assertEqual(audit['before'],self.marker);self.assertEqual(audit['after'],after)
        self.assertEqual(after['slots']['slot-0001']['device'],self.slot.stat().st_dev)
        self.assertEqual(after['slots']['slot-0001']['owner_receipt_hash'],r.digest(audit['proofs'][0]))
        for k in ('inode','driver','quota_id','limit_bytes'):self.assertEqual(after['slots']['slot-0001'][k],self.marker['slots']['slot-0001'][k])
        self.assertEqual(r.rebind_slots(self.root,'fixture','repeat',self.command),{'changed_slots':0,'audit':None})

    def test_failed_kernel_proof_does_not_change_receipts(self):
        before=(self.root/'.deployment.json').read_bytes()
        def fail(argv):return '256' if argv[0]=='btrfs' else '{"quota_denial":null}'
        with self.assertRaisesRegex(ValueError,'Kernel quota'):r.rebind_slots(self.root,'fixture','fixture',fail)
        self.assertEqual((self.root/'.deployment.json').read_bytes(),before)
        self.assertEqual(list(self.root.glob('.remount-rebind-*')),[])

    def test_changed_subvolume_inode_deployment_or_occupied_slot_is_refused(self):
        for change in ('inode','quota_id','deployment','occupied','missing','symlink'):
            with self.subTest(change=change):
                marker=copy.deepcopy(self.marker)
                if change=='inode':marker['slots']['slot-0001']['inode']+=1
                if change=='quota_id':marker['slots']['slot-0001']['quota_id']='0/999'
                if change=='deployment':marker['deployment_id']='different'
                if change=='occupied':(self.slot/'retained').write_text('never delete')
                if change=='missing':(self.root/'.pool/extra').mkdir()
                if change=='symlink':self.slot.rename(self.root/'retained');self.slot.symlink_to(self.root/'retained')
                self.write('.deployment.json',marker)
                with self.assertRaises(ValueError):r.validate_slots(self.root,'fixture',self.command)
                if change=='occupied':(self.slot/'retained').unlink()
                if change=='missing':(self.root/'.pool/extra').rmdir()
                if change=='symlink':self.slot.unlink();(self.root/'retained').rename(self.slot)
        self.assertFalse(any('quota_probe.py' in str(c) for c in self.calls))

    def test_wrong_mount_readonly_mount_and_wrong_backing_loop_are_refused(self):
        for fstype,source,options in (('xfs','/dev/loop7','rw,nosuid,nodev'),('btrfs','/dev/loop8','rw,nosuid,nodev'),('btrfs','/dev/loop7','ro,nosuid,nodev')):
            def run(argv):return json.dumps({'filesystems':[{'target':str(self.root),'fstype':fstype,'source':source,'options':options}]}) if argv[0]=='findmnt' else '{"loopdevices":[{"name":"/dev/loop7"}]}'
            with self.assertRaises(ValueError):r.mount_state(self.root,self.root.parent/'filesystem.img',run)
        def unmounted(argv):return json.dumps({'filesystems':[{'target':'/','fstype':'btrfs','source':'/dev/root','options':'rw'}]})
        self.assertEqual(r.mount_state(self.root,self.root.parent/'filesystem.img',unmounted),{'mounted':False})

    def test_published_workflow_busy_guard_active_execution_and_live_task_refuse_recovery(self):
        deployment={'project':'fixture','deployment_id':'fixture','control_table_id':'table1','workflow_ids':{'a':'one'}}
        good={'workflows':[{'id':'one','active':False,'activeVersionId':None}],'guard':[{'key':'global','busy':False}],'active':[]}
        for failure in ('published','guard','execution','container'):
            v=copy.deepcopy(good)
            if failure=='published':v['workflows'][0]['active']=True
            if failure=='guard':v['guard'][0]['busy']=True
            if failure=='execution':v['active']=[{'id':1}]
            def command(argv):return ('live-container' if failure=='container' else '') if 'ps' in argv else json.dumps(v)
            with self.subTest(failure=failure),self.assertRaises(ValueError):r.workflow_check(deployment,command)

    def test_unreconciled_state_is_never_released_or_rewritten(self):
        (self.root/'runner-state').mkdir();(self.root/'executor-state').mkdir()
        ledger=self.root/'runner-state/ledger.sqlite3';jobs=self.root/'executor-state/registry.sqlite3'
        with database(ledger) as c:
            c.executescript('CREATE TABLE reservation(id,attempt_id,hold_reason);INSERT INTO reservation VALUES(1,NULL,NULL);CREATE TABLE attempts(status);CREATE TABLE effects(status);CREATE TABLE advanced_events(sequence,kind,identity,body);')
        with database(jobs) as c:c.execute('CREATE TABLE jobs(body)')
        r.quiescent(self.root)
        for table,values in (('attempts',('running',)),('effects',('unknown',)),('advanced_events',(1,'broker_effect','write',json.dumps({'request_id':'unknown'}))),('jobs',(json.dumps({'state':'running','execution':{}}),))):
            db=jobs if table=='jobs' else ledger
            with database(db) as c:c.execute('INSERT INTO '+table+' VALUES('+','.join('?'*len(values))+')',values)
            with self.subTest(table=table),self.assertRaises(ValueError):r.quiescent(self.root)
            with database(db) as c:
                self.assertEqual(c.execute('SELECT count(*) FROM '+table).fetchone()[0],1)
                c.execute('DELETE FROM '+table)


class RecoveryCommand(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.base=Path(temporary.name);self.root=self.base/'workspaces';self.root.mkdir()
        self.image=self.base/'filesystem.img';self.image.touch()
        self.metadata=self.base/'current.json';self.metadata.write_text(json.dumps({
            'project':'software-factory','repository':'MBroholm/software-factory','storage_root':str(self.root),
            'root':str(self.base/'settings'),'deployment_id':'fixture','compose_env':str(self.base/'owner.env')}));self.metadata.chmod(0o600)
        from unittest.mock import patch
        self.patches=[patch.object(r,'ROOT',self.root),patch.object(r,'IMAGE',self.image),
            patch('factory.setup.deployment.metadata_path',return_value=self.metadata),
            patch.object(r,'workflow_check'),patch.object(r,'quiescent'),patch.object(r,'mount_state',return_value={'mounted':True}),
            patch.object(r,'validate_slots',return_value=({},['slot-0001'])),patch.object(r,'run'),
            patch.object(r,'rebind_slots',return_value={'changed_slots':1,'audit':'retained-audit'}),
            patch.object(r,'ledger_recovery',return_value={'snapshot_sha256':'a'*64,'device_reacceptance_required':True}),
            patch.object(r.subprocess,'run')]
        self.mocks=[p.start() for p in self.patches]
        for p in self.patches:self.addCleanup(p.stop)

    def invoke(self,*args):
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import io
        with patch.object(r.sys,'argv',['recover',*args]),redirect_stdout(io.StringIO()) as output:r.main()
        return json.loads(output.getvalue())

    def test_default_is_readonly_and_apply_restarts_paused_without_publishing(self):
        planned=self.invoke();self.assertFalse(planned['apply'])
        r.run.assert_not_called();r.rebind_slots.assert_not_called();r.subprocess.run.assert_not_called()
        self.assertTrue(planned['ledger']['device_reacceptance_required'])
        applied=self.invoke('--apply');self.assertTrue(applied['recovered'])
        self.assertEqual(r.ledger_recovery.call_args.kwargs['expected'], 'a'*64)
        self.assertTrue(r.ledger_recovery.call_args.kwargs['apply'])
        self.assertIn('stop',r.run.call_args.args[0])
        calls=[c.args[0] for c in r.subprocess.run.call_args_list]
        self.assertIn('up',calls[0]);self.assertEqual(calls[1][-1],'pause')
        self.assertFalse(applied['workflows_published'])
        self.assertNotIn('resume',str(calls));self.assertNotIn('qualify',str(calls))

    def test_refused_precheck_never_stops_mounts_or_refreshes_anything(self):
        r.workflow_check.side_effect=ValueError('published')
        with self.assertRaisesRegex(ValueError,'published'):self.invoke('--apply')
        r.run.assert_not_called();r.rebind_slots.assert_not_called();r.subprocess.run.assert_not_called()

    def test_missing_mount_uses_only_fixed_sudo_mount_before_paused_restart(self):
        r.mount_state.side_effect=[{'mounted':False},{'mounted':True}]
        self.invoke('--apply')
        calls=[c.args[0] for c in r.subprocess.run.call_args_list]
        self.assertEqual(calls[0],['sudo','--','mount','-o','loop,nosuid,nodev,compress=no',str(self.image),str(self.root)])
        self.assertIn('up',calls[1]);self.assertEqual(calls[2][-1],'pause')
        self.assertNotIn('mkfs',str(calls));self.assertNotIn('provision',str(calls))

    def test_failed_storage_proof_leaves_controller_stopped_and_never_restarts(self):
        r.rebind_slots.side_effect=ValueError('changed subvolume')
        with self.assertRaisesRegex(ValueError,'changed subvolume'):self.invoke('--apply')
        self.assertIn('stop',r.run.call_args.args[0]);r.subprocess.run.assert_not_called()

    def test_bad_ledger_plan_never_stops_services_or_changes_storage(self):
        r.ledger_recovery.side_effect=ValueError('retained history mismatch')
        with self.assertRaisesRegex(ValueError,'history mismatch'):self.invoke('--apply')
        r.run.assert_not_called();r.rebind_slots.assert_not_called();r.subprocess.run.assert_not_called()

    def test_failed_ledger_apply_never_restarts_services(self):
        r.ledger_recovery.side_effect=[{'snapshot_sha256':'a'*64},ValueError('device plan changed')]
        with self.assertRaisesRegex(ValueError,'plan changed'):self.invoke('--apply')
        self.assertIn('stop',r.run.call_args.args[0]);r.subprocess.run.assert_not_called()


class LedgerMaintenanceCommand(unittest.TestCase):
    def test_maintenance_container_is_no_deps_and_plan_has_no_apply(self):
        calls=[]
        def command(argv,**kwargs):
            calls.append(argv)
            return '{"snapshot_sha256":"planned"}'
        compose=['docker','compose']
        r.ledger_recovery(compose,'deployment',command=command)
        self.assertIn('--no-deps',calls[0]);self.assertNotIn('--apply',calls[0])
        self.assertIn('factory.setup.ledger_recovery',calls[0])
        r.ledger_recovery(compose,'deployment',apply=True,expected='planned',
                          owner_record='explicit owner apply',command=command)
        self.assertIn('--apply',calls[1]);self.assertIn('planned',calls[1])
        self.assertIn('explicit owner apply',calls[1])
