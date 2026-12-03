"""Prepare/review a product-only verifier baseline; never change live configuration.

Use an explicit reviewed Git commit. --build validates the image with the merged
utility and an outside-product mutation in disposable offline containers. This is
a task-specific example policy, not permission for arbitrary product/factory work.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

REPO=Path(__file__).resolve().parents[2]


def baseline(tree, revision, output_limit):
    if not re.fullmatch('[a-f0-9]{40}',revision):raise ValueError('Exact reviewed commit required')
    files={};total=0
    for record in tree.split(b'\0'):
        if not record:continue
        header,name=record.split(b'\t',1);mode,kind,oid,size=header.decode().split();name=name.decode('utf-8')
        if kind!='blob' or mode not in ('100644','100755','120000'):raise ValueError('Unsupported Git entry')
        if name.startswith('/') or any(p in ('','..','.git') for p in name.split('/')):raise ValueError('Unsafe source path')
        if not re.fullmatch('[a-f0-9]{40}',oid):raise ValueError('Exact Git blob required')
        total+=int(size)
        if name!='product' and not name.startswith('product/'):
            if name in files:raise ValueError('Duplicate baseline entry')
            files[name]={'mode':mode,'git_blob_sha1':oid}
    # Account for tar headers and room for small product/report changes. Actual
    # runner staging performs an independent exact-byte check before dispatch.
    estimated=total+len(tree.split(b'\0'))*1024+1024*1024
    if not files or estimated>=output_limit:raise ValueError('Source plus archive/report headroom exceeds output policy')
    return {'reviewed_revision':revision,'files':files},{'source_bytes':total,'estimated_output_bytes':estimated,'protected_files':len(files)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--revision',required=True);p.add_argument('--build',action='store_true');a=p.parse_args()
    def git(*args):return subprocess.check_output(['git','-c','core.hooksPath=/dev/null',*args],cwd=REPO,timeout=30)
    revision=git('rev-parse','--verify',a.revision+'^{commit}').decode().strip()
    policy=json.loads((REPO/'factory/config/product-text-stats-policy.json').read_bytes())
    manifest,summary=baseline(git('ls-tree','-r','-l','-z',revision),revision,policy['limits']['output_bytes'])
    parent=REPO/'factory/local/operational/baseline-review';parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix=revision[:12]+'-',dir=parent));root.chmod(0o700)
    def save(name,value):
        path=root/name;path.write_text(json.dumps(value,indent=2)+'\n');path.chmod(0o600)
    save('protected-baseline.json',manifest)
    versions=json.loads((REPO/'factory/containers/versions.json').read_bytes())
    base=versions['operational_images']['product_verifier']['reference']
    if not re.fullmatch(r'factory-verifier@sha256:[a-f0-9]{64}',base):raise ValueError('Reviewed local immutable verifier required')
    dockerfile='FROM '+base+'\nCOPY protected-baseline.json /opt/factory/product-checks/protected-baseline.json\nRUN chmod 444 /opt/factory/product-checks/protected-baseline.json\n'
    (root/'Dockerfile').write_text(dockerfile)
    review={'reviewed_revision':revision,**summary,'built':False,'live_configuration_changed':False,'task_specific':True}
    if a.build:
        d=['docker','--context','factory-isolated']
        def call(args,**kw):return subprocess.run(d+args,check=True,capture_output=True,timeout=120,**kw)
        endpoint=json.loads(call(['context','inspect','factory-isolated']).stdout)[0]['Endpoints']['docker']['Host']
        info=json.loads(call(['info','--format','{{json .SecurityOptions}}']).stdout)
        if endpoint!=f'unix:///run/user/{os.getuid()}/docker.sock' or 'name=rootless' not in info:raise ValueError('Dedicated owner rootless daemon required')
        inspected=json.loads(call(['image','inspect',base]).stdout)[0]
        if inspected['Id']!='sha256:'+base.split('sha256:')[1]:raise ValueError('Local verifier content ID mismatch')
        base_tag='factory-verifier:baseline-base-'+inspected['Id'].split(':')[1][:16]
        call(['tag',base,base_tag])
        (root/'Dockerfile').write_text(dockerfile.replace('FROM '+base,'FROM '+base_tag,1))
        tag='factory-verifier:baseline-'+root.name
        build=subprocess.run(d+['build','--pull=false','--network=none','-t',tag,str(root)],capture_output=True,timeout=120)
        (root/'build.log').write_bytes(build.stdout+build.stderr)
        if build.returncode:raise SystemExit('Verifier build failed: '+build.stderr.decode()[-1500:])
        image=json.loads(call(['image','inspect',tag]).stdout)[0]['Id'];reference='factory-verifier@'+image
        workspace=root/'positive';workspace.mkdir(mode=0o700)
        with tarfile.open(fileobj=io.BytesIO(git('archive',revision))) as archive:archive.extractall(workspace,filter='data')
        negative=root/'negative';shutil.copytree(workspace,negative,symlinks=True)
        readme=negative/'README.md'
        if not readme.is_file() or readme.is_symlink():raise ValueError('Regular README negative fixture required')
        readme.write_bytes(readme.read_bytes()+b'\nOutside-product negative fixture\n')
        script="import json,subprocess,sys; p=subprocess.run([sys.executable,'-I','-B','/opt/factory/harness.py','--start-directory','/opt/factory/product-checks','--report','/tmp/report.json'],capture_output=True);print(open('/tmp/report.json').read());sys.exit(p.returncode)"
        results={}
        for name,path in [('positive',workspace),('outside-product-negative',negative)]:
            result=subprocess.run(d+['run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                '--memory','512m','--pids-limit','128','--tmpfs','/tmp:rw,nosuid,nodev,size=32m','-v',str(path)+':/workspace:ro,Z',
                '--label','factory.role=baseline-review','--entrypoint','python',reference,'-I','-c',script],capture_output=True,timeout=45)
            if not result.stdout:raise ValueError('Verifier did not produce structured results: '+result.stderr.decode()[-500:])
            report=json.loads(result.stdout);save(name+'-report.json',report)
            events=report['events'];failed=[e['id'] for e in events if e['outcome']!='passed']
            if name=='positive' and (result.returncode or len(events)!=12 or failed):raise ValueError('Merged product fails trusted acceptance')
            if name!='positive' and (result.returncode==0 or len(failed)!=1 or not failed[0].endswith('test_changes_are_confined_to_product')):raise ValueError('Outside-product negative check did not fail exactly')
            results[name]={'tests':len(events),'failed':failed,'exit_code':result.returncode}
        policy['reviewed_revision']=revision
        for suite in policy['suites']:suite['image']=reference
        save('policy.json',policy)
        review.update(built=True,reference=reference,image_id=image,checks=results,policy_sha256=hashlib.sha256(json.dumps(policy,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest())
    save('review.json',review)
    print(json.dumps({**review,'review_directory':str(root)}))


if __name__=='__main__':main()
