"""One-time owner-run quota prerequisite for the volume-based Compose factory."""
import argparse
import importlib.util
import json
from pathlib import Path
import uuid


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owner',required=True)
    parser.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    spec=importlib.util.spec_from_file_location('quota_provisioner',Path(__file__).with_name('provision-test-quota.py'))
    quota=importlib.util.module_from_spec(spec);spec.loader.exec_module(quota)
    base=Path('/var/lib/software-factory')
    record=quota.plan(args.owner,str(uuid.uuid4()))
    record.update(base=str(base),image=str(base/'filesystem.img'),storage_root=str(base/'workspaces'))
    if base.exists():raise ValueError('Existing storage retained; this command is first-time provisioning only')
    result=quota.apply(record) if args.apply else {'apply':False,'plan':record}
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
