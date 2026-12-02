"""Read-only real Unix adapter probe, pinned to the designated local daemon.

No create/start/stop/pull/network/storage request is issued. This does not prove
runtime profiles, quotas, supervisor behavior or isolation.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from factory.executor.engine import UnixHTTP,API_VERSION,digest_reference
from urllib.parse import quote


def main():
    context=json.loads(subprocess.check_output(['docker','context','inspect','factory-isolated'],timeout=5))[0]
    endpoint=context['Endpoints']['docker']['Host']
    if endpoint!=f'unix:///run/user/{os.getuid()}/docker.sock':raise SystemExit('Unexpected designated daemon endpoint')
    client=UnixHTTP(endpoint.removeprefix('unix://'))
    status,version=client.request('GET','/version')
    if status!=200 or version.get('ApiVersion')!=API_VERSION:raise SystemExit('Reviewed Engine API version required')
    status,info=client.request('GET','/info')
    if (status!=200 or 'name=rootless' not in info.get('SecurityOptions',[]) or
        str(info.get('CgroupVersion'))!='2' or info.get('LiveRestoreEnabled') is not False):
        raise SystemExit('Rootless cgroup-v2 daemon without live restore required')
    versions=json.loads(Path('factory/containers/versions.json').read_text())
    image=versions['base_images']['python']
    status,installed=client.request('GET','/images/'+quote(image,safe='')+'/json')
    if status!=200 or digest_reference(image) not in [digest_reference(ref) for ref in installed.get('RepoDigests',[])]:
        raise SystemExit('Previously prepared pinned Python base image required; probe never pulls')
    print(json.dumps({'probe':'read-only-Unix-Engine-adapter','context':'factory-isolated','engine':version['Version'],
        'api':API_VERSION,'rootless':True,'cgroup_version':2,'live_restore':False,'pinned_python_image_found':True,
        'daemon_id_sha256':hashlib.sha256(info['ID'].encode()).hexdigest(),'mutations':0}))


if __name__=='__main__':main()
