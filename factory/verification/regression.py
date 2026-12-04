"""Run the complete offline regression suite from any working directory.

No Docker Engine, provider or GitHub access. Python suites run in separate
processes so their generic module names (support, test_runtime, etc.) cannot
collide. Native probes are deliberately not auto-discovered.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path.cwd() if Path(__file__).parent==Path('/opt/factory') else Path(__file__).resolve().parents[2]
PYTHON_SUITES=(('runner','factory/runner/tests'),('executor','factory/executor/tests'),
               ('gateway','factory/gateway/tests'),('product','product/tests'))
NODE_CHECKS=(
    'factory/tests/check-refinement.cjs',
    'factory/tests/check-setup-mapping.cjs',
    'factory/tests/integration/check-mapping.cjs',
    'factory/tests/integration/check-workflows.cjs',
    'factory/tests/integration/check-isolated-boundary.cjs',
    'factory/tests/integration/check-publication.cjs',
    'factory/tests/integration/check-collector-journey.cjs',
)
OPTIONAL_PRODUCT='product.no-tests-available'


def run_suite(root, *, python=sys.executable, harness=None, timeout=120):
    root=Path(root).resolve()
    harness=Path(harness or (Path('/opt/factory/harness.py') if Path('/opt/factory/harness.py').is_file() else root/'factory/verification/harness.py')).resolve()
    events=[];groups=[]
    environment={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','FACTORY_TEST_PYTHON':python}
    # Never inherit deployment configuration or credentials into child checks.
    for key in list(environment):
        if key.startswith(('GITHUB_','GH_','OPENAI_','N8N_','COMPOSE_')) or key.startswith('FACTORY_') and key!='FACTORY_TEST_PYTHON':
            environment.pop(key,None)
    def command(name, argv, report=None):
        try:
            with tempfile.TemporaryFile() as output:
                result=subprocess.run(argv,cwd=root,env=environment,stdout=output,stderr=subprocess.STDOUT,timeout=timeout)
                output.seek(0,2);size=output.tell();output.seek(max(0,size-32768))
                log=output.read().decode(errors='replace')
            if report is not None and report.exists():
                raw=json.loads(report.read_bytes())
                if raw.get('version')!=1 or not isinstance(raw.get('events'),list):raise ValueError('Invalid test report')
                items=[{'id':name+'.'+e['id'],'outcome':e['outcome']} for e in raw['events']]
                if not items:raise ValueError('Required suite discovered zero tests')
                events.extend(items)
                if result.returncode and not any(e['outcome'] in ('failed','errored') for e in items):
                    events.append({'id':name+'.process-exit','outcome':'errored'})
            else:
                events.append({'id':name,'outcome':'passed' if result.returncode==0 and report is None else 'errored'})
            passed=result.returncode==0 and not any(e['outcome'] in ('failed','errored') for e in events if e['id'].startswith(name+'.'))
        except (OSError,ValueError,subprocess.TimeoutExpired) as error:
            passed=False;log=str(error)
            events.append({'id':name+'.execution','outcome':'errored'})
        groups.append({'id':name,'passed':passed,'log':log})
        print(('PASS ' if passed else 'FAIL ')+name,flush=True)
        if not passed:print(log,flush=True)
    with tempfile.TemporaryDirectory(prefix='factory-regression-') as temporary:
        for name,folder in PYTHON_SUITES:
            path=root/folder
            if name=='product' and not path.is_symlink() and (not path.exists() or path.is_dir() and not list(path.rglob('test*.py'))):
                events.append({'id':OPTIONAL_PRODUCT,'outcome':'skipped'})
                groups.append({'id':name,'passed':True,'note':'No automated product tests available'})
                print('NOTICE No automated product tests available',flush=True)
                continue
            if not path.is_dir() or path.is_symlink():
                events.append({'id':name+'.discovery','outcome':'errored'})
                groups.append({'id':name,'passed':False,'note':'Required test directory missing/invalid'})
                print('FAIL '+name+': required test directory missing/invalid',flush=True)
                continue
            command(name,[python,'-I','-B',str(harness),'--start-directory',folder,'--report',str(Path(temporary)/(name+'.json'))],Path(temporary)/(name+'.json'))
        command('compose.configuration',[python,'factory/tests/integration/check-compose.py'])
        for kind in ('refine','reserve','collect','track'):
            command('generator.'+kind,['node',f'factory/scripts/build-{kind}.cjs','--check'])
        for check in NODE_CHECKS:
            command(check,['node',check])
    return {'version':1,'events':events},groups


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',help='New unittest-json report file')
    parser.add_argument('--summary',help='New per-suite summary/log JSON file')
    parser.add_argument('--timeout',type=int,default=120,help='Seconds per test process')
    args=parser.parse_args()
    for value in (args.report,args.summary):
        if value and Path(value).exists():parser.error('Output already exists: '+value)
    if not 1<=args.timeout<=300:parser.error('Timeout must be between 1 and 300 seconds')
    report,groups=run_suite(ROOT,timeout=args.timeout)
    for value,data in ((args.report,report),(args.summary,groups)):
        if value:
            with Path(value).open('x') as output:json.dump(data,output,indent=2)
    failed=sum(not g['passed'] for g in groups)
    print(f'{len(groups)} groups; {failed} failed',flush=True)
    return 1 if failed else 0


if __name__=='__main__':raise SystemExit(main())
