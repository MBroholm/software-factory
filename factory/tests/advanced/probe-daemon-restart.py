"""Empty designated-daemon session test; explicit restart, no active-job claim."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from factory.executor.daemon_identity import capture,verify

DOCKER=['docker','--context','factory-isolated']
def call(args):return subprocess.check_output([*DOCKER,*args],stderr=subprocess.PIPE,timeout=10)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--restart',action='store_true');args=parser.parse_args()
    socket=f'/run/user/{os.getuid()}/docker.sock'
    target=json.loads(call(['context','inspect','factory-isolated']))[0]
    if target['Endpoints']['docker']['Host']!='unix://'+socket:raise ValueError('isolated endpoint mismatch')
    info=json.loads(call(['info','--format','{{json .}}']))
    if 'name=rootless' not in info['SecurityOptions'] or info['LiveRestoreEnabled']:raise ValueError('dedicated rootless daemon required')
    if call(['ps','-aq']).strip():raise ValueError('daemon restart fixture requires no containers at all')
    marker=capture(socket,info['ID']);verify(marker,info['ID'],marker['boot_id'],proc_root='/proc')
    group=subprocess.check_output(['systemctl','--user','show','docker.service','--property=ControlGroup','--value'],timeout=5).decode().strip()
    if not group.endswith('/docker.service') or ('0::'+group) not in Path('/proc/'+str(marker['process']['pid'])+'/cgroup').read_text().splitlines():
        raise ValueError('actual endpoint daemon must belong to this exact user service')
    if not args.restart:
        print(json.dumps({'restart':False,'target_verified':True,'empty':True}));return
    output=ROOT/'factory/local/advanced-test'/('daemon-restart-'+uuid.uuid4().hex);output.mkdir(mode=0o700)
    subprocess.run(['systemctl','--user','restart','docker.service'],capture_output=True,check=True,timeout=30)
    until=time.monotonic()+20
    while True:
        try:
            after=json.loads(call(['info','--format','{{json .}}']));new=capture(socket,after['ID']);break
        except Exception:
            if time.monotonic()>until:raise
            time.sleep(.2)
    refused=False
    try:verify(marker,info['ID'],marker['boot_id'],proc_root='/proc')
    except Exception:refused=True
    if not refused or new['daemon_session']==marker['daemon_session'] or after['ID']!=info['ID']:
        raise ValueError('old daemon process lifetime did not fail closed')
    receipt={'fixture':'empty-daemon-restart-identity','passed':True,'before':marker,'after':new,
        'old_session_refused':True,'active_jobs_tested':False,'context':'factory-isolated'}
    path=output/'evidence.json';path.write_text(json.dumps(receipt,indent=2));path.chmod(0o600)
    print(json.dumps({'passed':True,'fixture':receipt['fixture'],'active_jobs_tested':False,
        'private_receipts':str(output.relative_to(ROOT))}))


if __name__=='__main__':main()
