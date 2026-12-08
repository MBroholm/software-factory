"""Native recovery probe against an existing, separately mounted test quota pool.

Never mounts, provisions, unmounts or touches operational storage. Owner mounts
its original test backing file first. Device-only receipts may be refreshed after
real EDQUOT proofs; the command then repeats recovery to check idempotence.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.setup.recovery import mount_state, validate_slots, rebind_slots


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deployment',required=True)
    args=parser.parse_args()
    if str(uuid.UUID(args.deployment))!=args.deployment:parser.error('Canonical isolated test deployment UUID required')
    root=Path('/var/lib')/('factory-isolated-quota-'+args.deployment)/'workspaces'
    if subprocess.check_output(['docker','--context','factory-isolated','ps','-q','--filter','label=factory.deployment='+args.deployment],text=True).strip():
        raise ValueError('Test jobs are still running')
    if not mount_state(root,root.parent/'filesystem.img')['mounted']:raise ValueError('Owner must mount the existing isolated test pool first')
    marker,changed=validate_slots(root,args.deployment)
    provisioning=(root/'.provisioning.json').read_bytes()
    result=rebind_slots(root,args.deployment,'Owner-authorized isolated native recovery probe')
    after,remaining=validate_slots(root,args.deployment)
    assert not remaining and (root/'.provisioning.json').read_bytes()==provisioning
    for name,old in marker['slots'].items():
        assert all(after['slots'][name][k]==old[k] for k in ('driver','quota_id','limit_bytes','inode'))
    repeat=rebind_slots(root,args.deployment,'Repeat native probe')
    assert repeat=={'changed_slots':0,'audit':None}
    print(json.dumps({'passed':True,'target':'isolated-test','deployment_id':args.deployment,
        'original_slots':len(marker['slots']),'changed_devices':changed,**result,
        'repeat_noop':True,'original_provisioning_sha256':hashlib.sha256(provisioning).hexdigest(),
        'operational_storage_changed':False}))


if __name__=='__main__':main()
