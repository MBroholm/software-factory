"""Owner-run Fedora prerequisite: a new bounded filesystem, never /home quotas.

Default is a read-only plan. --apply requires sudo and creates one fresh 2 GiB
loop-backed btrfs filesystem with eight 64 MiB job slots. No fstab/service edit,
existing filesystem quota change, credential handling or Docker launch occurs.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import time
import uuid

SIZE=2*1024**3
LIMIT=64*1024**2


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'))
def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()


def plan(owner,deployment):
    account=pwd.getpwnam(owner)
    if account.pw_uid==0:raise ValueError('unprivileged Fedora owner required')
    if str(uuid.UUID(deployment))!=deployment:raise ValueError('canonical deployment UUID required')
    base=Path('/var/lib')/('factory-isolated-quota-'+deployment)
    return {'version':1,'deployment_id':deployment,'owner':owner,'uid':account.pw_uid,
        'gid':account.pw_gid,'base':str(base),'image':str(base/'filesystem.img'),
        'storage_root':str(base/'workspaces'),'image_bytes':SIZE,'slot_bytes':LIMIT,'slots':8,
        'changes_shared_home_quotas':False,'persists_mount_in_fstab':False,
        'selinux':'label only the new filesystem container_file_t when SELinux is enabled'}


def apply(record):
    if os.geteuid()!=0:raise ValueError('--apply requires owner-run sudo')
    if 'ID=fedora' not in Path('/etc/os-release').read_text().splitlines():raise ValueError('Fedora-only test prerequisite tool')
    tools={name:shutil.which(name,path='/usr/sbin:/usr/bin:/sbin:/bin') for name in ('mkfs.btrfs','btrfs','mount','selinuxenabled','chcon')}
    if not all(tools.values()):raise ValueError('required Fedora filesystem/SELinux tools unavailable')
    base=Path(record['base']);root=Path(record['storage_root'])
    if base.exists() or base.is_symlink():raise ValueError('fresh deployment path required; no overwrite or retry')
    if any(path.is_symlink() for path in base.parents):raise ValueError('real system parent required')
    usage=os.statvfs(base.parent)
    if usage.f_bavail*usage.f_frsize<SIZE+512*1024**2:raise ValueError('backing image plus host reserve unavailable')
    def run(name,*args):
        return subprocess.check_output([tools[name],*map(str,args)],stderr=subprocess.PIPE,timeout=60).decode().strip()
    base.mkdir(mode=0o711)
    fd=os.open(record['image'],os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    try:os.posix_fallocate(fd,0,SIZE);os.fsync(fd)
    finally:os.close(fd)
    root.mkdir(mode=0o700)
    run('mkfs.btrfs',record['image'])
    run('mount','-o','loop,nosuid,nodev,compress=no',record['image'],root)
    run('btrfs','quota','enable',root)
    run('btrfs','quota','rescan','-w',root)
    uid,gid=record['uid'],record['gid']
    os.chmod(root,0o700);os.chown(root,uid,gid)
    pool=root/'.pool';pool.mkdir(mode=0o700);os.chown(pool,uid,gid)
    slots={};owner_receipts=[]
    for index in range(1,record['slots']+1):
        name=f'slot-{index:04d}';slot=pool/name
        run('btrfs','subvolume','create',slot)
        run('btrfs','qgroup','limit',str(LIMIT),slot)
        rootid=run('btrfs','inspect-internal','rootid',slot)
        if not rootid.isdecimal():raise ValueError('kernel subvolume identity unavailable')
        os.chmod(slot,0o700);os.chown(slot,uid,gid);st=slot.stat()
        receipt={'driver':'btrfs-qgroup','quota_id':'0/'+rootid,'limit_bytes':LIMIT,
            'device':st.st_dev,'inode':st.st_ino}
        owner={'deployment_id':record['deployment_id'],'slot':name,'quota':receipt,
            'provisioning_hash':digest(record),'recorded_at':time.time(),
            'kernel_exhaustion_proven':False}
        owner_receipts.append(owner);slots[name]={**receipt,'owner_receipt_hash':digest(owner)}
    if subprocess.run([tools['selinuxenabled']],check=False).returncode==0:
        run('chcon','-R','-t','container_file_t',root)
    def write(name,value):
        path=root/name
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as stream:
            stream.write(canonical(value)+'\n');stream.flush();os.fsync(stream.fileno())
        os.chown(path,uid,gid)
    write('.provisioning.json',{'plan':record,'owner_receipts':owner_receipts,
        'tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    write('.deployment.json',{'version':1,'deployment_id':record['deployment_id'],'slots':slots})
    return {'provisioned':True,'storage_root':str(root),'kernel_exhaustion_proven':False,
        'next':'Trusted isolated EDQUOT and job-profile probes; admission stays disabled.'}


def added_slot_plan(record):
    """Append one new quota slot; never reclaim an occupied or uncertain one."""
    import stat
    root=Path(record['storage_root'])
    if any(p.is_symlink() for p in (root,*root.parents)):raise ValueError('real provisioned root required')
    def read(name):
        path=root/name;st=path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=record['uid'] or st.st_mode&0o077 or st.st_size>1048576:
            raise ValueError('original private owner provisioning required')
        return json.loads(path.read_bytes())
    original=read('.provisioning.json');marker=read('.deployment.json')
    if original['plan']!=record or marker['deployment_id']!=record['deployment_id'] or not 1<=len(marker['slots'])<256:
        raise ValueError('original provisioning identity mismatch')
    import re
    if any(not re.fullmatch('slot-[0-9]{4}',name) for name in marker['slots']):raise ValueError('typed original slots required')
    name='slot-'+str(max(int(n[5:]) for n in marker['slots'])+1).zfill(4)
    if (root/'.pool'/name).exists() or (root/('.slot-addition-'+name+'.json')).exists():raise ValueError('fresh appended slot required; incomplete work is held')
    return {'version':1,'deployment_id':record['deployment_id'],'owner':record['owner'],'storage_root':str(root),
        'slot':name,'slot_bytes':LIMIT,'previous_marker_sha256':hashlib.sha256((root/'.deployment.json').read_bytes()).hexdigest(),
        'changes_existing_slots':False,'releases_held_jobs':False,'grows_backing_image':False},marker


def verify_original_mount(record,run):
    """List mode is required: --associated alone uses legacy text output."""
    root=Path(record['storage_root'])
    mounts=json.loads(run('findmnt','--json','--target',root,'--output','TARGET,FSTYPE,SOURCE'))['filesystems']
    loops=json.loads(run('losetup','--list','--json','--output','NAME','--associated',record['image']))['loopdevices']
    if len(mounts)!=1 or mounts[0]['target']!=str(root) or mounts[0]['fstype']!='btrfs' or mounts[0]['source'].split('[',1)[0] not in {v['name'] for v in loops}:
        raise ValueError('exact original loop-backed btrfs mount required')


def add_slot(record):
    if os.geteuid()!=0:raise ValueError('--add-slot --apply requires owner-run sudo')
    if 'ID=fedora' not in Path('/etc/os-release').read_text().splitlines():raise ValueError('Fedora-only test prerequisite tool')
    addition,marker=added_slot_plan(record);root=Path(record['storage_root']);pool=root/'.pool'
    tools={name:shutil.which(name,path='/usr/sbin:/usr/bin:/sbin:/bin') for name in ('btrfs','findmnt','losetup','selinuxenabled','chcon')}
    if not all(tools.values()):raise ValueError('original provisioning tools required')
    def run(name,*args):return subprocess.check_output([tools[name],*map(str,args)],stderr=subprocess.PIPE,timeout=60).decode().strip()
    verify_original_mount(record,run)
    for path in (root,pool):
        st=path.stat()
        if not path.is_dir() or path.is_symlink() or st.st_uid!=record['uid'] or st.st_mode&0o077:raise ValueError('original private owner pool required')
    usage=os.statvfs(root)
    if usage.f_bavail*usage.f_frsize<512*1024**2+LIMIT:raise ValueError('existing filesystem reserve unavailable')
    import fcntl
    fd=os.open(root/'.pool.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        os.fchown(fd,record['uid'],record['gid'])
        current,_=added_slot_plan(record)
        if current!=addition:raise ValueError('owner provisioning changed while waiting')
        name=addition['slot'];slot=pool/name
        run('btrfs','subvolume','create',slot);run('btrfs','qgroup','limit',LIMIT,slot)
        quota_id=run('btrfs','inspect-internal','rootid',slot)
        if not quota_id.isdecimal():raise ValueError('actual subvolume identity required')
        if subprocess.run([tools['selinuxenabled']],check=False).returncode==0:run('chcon','-t','container_file_t',slot)
        os.chmod(slot,0o700);os.chown(slot,record['uid'],record['gid']);st=slot.stat()
        quota={'driver':'btrfs-qgroup','quota_id':'0/'+quota_id,'limit_bytes':LIMIT,'device':st.st_dev,'inode':st.st_ino}
        receipt={**addition,'quota':quota,'recorded_at':time.time(),'kernel_exhaustion_proven':False,
            'tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        path=root/('.slot-addition-'+name+'.json')
        out=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(out,'w') as stream:
            os.fchown(stream.fileno(),record['uid'],record['gid']);stream.write(canonical(receipt)+'\n');stream.flush();os.fsync(stream.fileno())
        marker['slots'][name]={**quota,'owner_receipt_hash':digest(receipt)}
        import tempfile
        out,temporary=tempfile.mkstemp(prefix='.deployment-',dir=root)
        try:
            with os.fdopen(out,'w') as stream:
                os.fchown(stream.fileno(),record['uid'],record['gid']);stream.write(canonical(marker)+'\n');stream.flush();os.fsync(stream.fileno())
            os.replace(temporary,root/'.deployment.json')
            directory=os.open(root,os.O_DIRECTORY)
            try:os.fsync(directory)
            finally:os.close(directory)
        finally:
            if Path(temporary).exists():Path(temporary).unlink()
        return {'provisioned':True,'storage_root':str(root),'added_slot':name,'kernel_exhaustion_proven':False,'held_jobs_released':False}
    finally:os.close(fd)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owner',required=True);parser.add_argument('--deployment',required=True)
    parser.add_argument('--add-slot',action='store_true',help='append one fresh 64 MiB slot inside the existing filesystem, preserving held slots');parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    record=plan(args.owner,args.deployment)
    try:
        if args.add_slot:result=add_slot(record) if args.apply else {'apply':False,'plan':added_slot_plan(record)[0]}
        else:result=apply(record) if args.apply else {'apply':False,'plan':record}
    except Exception:
        # Never delete or overwrite a partially prepared filesystem. Its exact
        # path is recorded so the owner can inspect it before any recovery.
        print(json.dumps({'provisioned':False,'inspect_path':record['base']}))
        raise
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
