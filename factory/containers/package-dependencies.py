"""Export/import a portable image dependency release, never deployment state.

The archive contains only exact versioned images: no volumes, configuration,
credentials or job history. Import is used on hosts without cached images.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[2]
D=['docker','--context','factory-isolated']


def references():
    versions=json.loads((ROOT/'factory/containers/versions.json').read_text())
    result={role:value['reference'] for role,value in versions['dependency_images'].items()}
    result['n8n']=versions['base_images']['n8n_native_expression_test']
    result['test-tools']=versions['test_tools_image']
    return result


def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('export','import','ensure'))
    parser.add_argument('--directory',default=str(ROOT/'factory/local/package/dependencies'))
    args=parser.parse_args()
    root=Path(args.directory).absolute()
    def call(argv,timeout=30):return subprocess.check_output(D+argv,stderr=subprocess.PIPE,timeout=timeout)
    context=json.loads(call(['context','inspect','factory-isolated']))[0]
    info=json.loads(call(['info','--format','{{json .SecurityOptions}}']))
    if context['Endpoints']['docker']['Host']!=f'unix:///run/user/{os.getuid()}/docker.sock' or 'name=rootless' not in info:
        raise ValueError('Dedicated owner rootless Engine required')
    images=references()
    def aliases():
        for role in ('runner','agent'):
            if role not in images:continue
            image=images[role]
            expected=image.split('sha256:')[1]
            inspected=json.loads(call(['image','inspect',image]))[0]
            if inspected['Id']!='sha256:'+expected:raise ValueError('Dependency content identity changed')
            call(['tag',image,'factory-dependency-'+role+':'+expected[:20]])
    if args.action=='ensure':
        missing=[]
        for role,image in images.items():
            try:call(['image','inspect',image])
            except subprocess.CalledProcessError:missing.append(role)
        if not missing:
            aliases()
            print(json.dumps({'available':True,'images':len(images),'imported':False}));return
        if not (root/'manifest.json').is_file():
            raise ValueError('Image dependencies unavailable: '+','.join(missing)+'. Supply the portable dependency release at '+str(root)+' (images.tar and manifest.json).')
    archive=root/'images.tar';manifest=root/'manifest.json'
    if args.action=='export':
        if root.exists():raise ValueError('Fresh dependency release directory required')
        root.mkdir(mode=0o700,parents=True)
        try:
            aliases()
            tags=['factory-dependency-'+role+':'+images[role].split('sha256:')[1][:20] for role in ('runner','agent')]
            subprocess.run(D+['image','save','--output',str(archive),*images.values(),*tags],check=True,timeout=600)
            archive.chmod(0o600)
            manifest.write_text(json.dumps({'version':1,'images':images,'bytes':archive.stat().st_size,'sha256':digest(archive)},indent=2)+'\n')
            manifest.chmod(0o600)
        except BaseException:
            # Incomplete artifacts have no valid published manifest.
            if manifest.exists():manifest.unlink()
            raise
        print(json.dumps({'exported':True,'directory':str(root),'deployment_state_included':False}));return
    if any(p.is_symlink() for path in (root,archive,manifest) for p in (path,*path.parents)):
        raise ValueError('Real dependency release paths required')
    record=json.loads(manifest.read_bytes())
    if set(record)!={'version','images','bytes','sha256'} or record['version']!=1 or record['images']!=images:
        raise ValueError('Dependency release does not match versioned image pins')
    if not archive.is_file() or archive.stat().st_size!=record['bytes'] or digest(archive)!=record['sha256']:
        raise ValueError('Dependency release archive is incomplete or changed')
    # Docker loads image data only. No container or service is started.
    subprocess.run(D+['image','load','--input',str(archive)],check=True,timeout=600)
    for image in images.values():call(['image','inspect',image])
    aliases()
    print(json.dumps({'available':True,'images':len(images),'imported':True,'services_started':False}))


if __name__=='__main__':main()
