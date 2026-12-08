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
import xml.etree.ElementTree as ET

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


def node_product_tests(root):
    product=root/'product'
    if product.is_symlink() or product.exists() and not product.is_dir():
        raise ValueError('real product directory required')
    files=sorted(p for p in product.rglob('*') if p.name.endswith(('.test.js','.test.cjs','.test.mjs')))
    if any(p.is_symlink() or not p.is_file() for p in files):
        raise ValueError('real Node product test files required')
    return [p.relative_to(root).as_posix() for p in files]


def node_events(path,root):
    if not path.is_file() or path.stat().st_size>1024*1024:
        raise ValueError('bounded Node test report required')
    raw=path.read_bytes()
    if b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:raise ValueError('plain Node JUnit report required')
    tree=ET.fromstring(raw)
    if tree.tag!='testsuites':raise ValueError('Node JUnit report required')
    cases=list(tree.iter('testcase'))
    if not cases:raise ValueError('Node product suite discovered zero tests')
    events=[]
    for index,case in enumerate(cases):
        name=case.get('name')
        if not name:raise ValueError('named Node test required')
        outcome=('errored' if case.find('error') is not None else 'failed' if case.find('failure') is not None
                 else 'skipped' if case.find('skipped') is not None else 'passed')
        # Node reports an empty file as one successful file-level test. Require
        # actual registered cases rather than certifying that stand-in.
        filename=case.get('file','')
        try:relative=Path(filename).relative_to(root).as_posix()
        except ValueError:relative=filename
        if outcome=='passed' and name in (filename,relative):
            raise ValueError('Node product file discovered zero named tests')
        events.append({'id':f'node.{index}.{name}','outcome':outcome})
    return events


def run_suite(root, *, python=sys.executable, harness=None, timeout=120):
    root=Path(root).resolve()
    harness=Path(harness or (Path('/opt/factory/harness.py') if Path('/opt/factory/harness.py').is_file() else root/'factory/verification/harness.py')).resolve()
    events=[];groups=[]
    environment={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','FACTORY_TEST_PYTHON':python}
    # Never inherit deployment configuration or credentials into child checks.
    for key in list(environment):
        if key.startswith(('GITHUB_','GH_','OPENAI_','N8N_','COMPOSE_')) or key.startswith('FACTORY_') and key!='FACTORY_TEST_PYTHON':
            environment.pop(key,None)
    def command(name, argv, report=None, junit=None):
        try:
            with tempfile.TemporaryFile() as output:
                result=subprocess.run(argv,cwd=root,env=environment,stdout=output,stderr=subprocess.STDOUT,timeout=timeout)
                output.seek(0,2);size=output.tell();output.seek(max(0,size-32768))
                log=output.read().decode(errors='replace')
            if junit is not None:
                items=[{'id':name+'.'+e['id'],'outcome':e['outcome']} for e in node_events(junit,root)]
                events.extend(items)
                if result.returncode and not any(e['outcome'] in ('failed','errored') for e in items):
                    events.append({'id':name+'.process-exit','outcome':'errored'})
            elif report is not None and report.exists():
                raw=json.loads(report.read_bytes())
                if raw.get('version')!=1 or not isinstance(raw.get('events'),list):raise ValueError('Invalid test report')
                items=[{'id':name+'.'+e['id'],'outcome':e['outcome']} for e in raw['events']]
                if not items:raise ValueError('Required suite discovered zero tests')
                events.extend(items)
                if result.returncode and not any(e['outcome'] in ('failed','errored') for e in items):
                    events.append({'id':name+'.process-exit','outcome':'errored'})
            else:
                events.append({'id':name,'outcome':'passed' if result.returncode==0 and report is None else 'errored'})
            rejected=('failed','errored','skipped') if junit is not None else ('failed','errored')
            passed=result.returncode==0 and not any(e['outcome'] in rejected for e in events if e['id'].startswith(name+'.'))
        except (OSError,ValueError,ET.ParseError,subprocess.TimeoutExpired) as error:
            passed=False;log=str(error)
            events.append({'id':name+'.execution','outcome':'errored'})
        groups.append({'id':name,'passed':passed,'log':log})
        print(('PASS ' if passed else 'FAIL ')+name,flush=True)
        if not passed:print(log,flush=True)
    with tempfile.TemporaryDirectory(prefix='factory-regression-') as temporary:
        def node_command(group,files):
            junit=Path(temporary)/(group+'.xml')
            command(group,['node','--test','--test-isolation=none','--test-reporter=junit',
                           '--test-reporter-destination='+str(junit),*files],junit=junit)
        for name,folder in PYTHON_SUITES:
            path=root/folder
            node_files=[]
            if name=='product':
                try:node_files=node_product_tests(root)
                except ValueError as error:
                    groups.append({'id':name,'passed':False,'log':str(error)});events.append({'id':name+'.discovery','outcome':'errored'});continue
            if name=='product' and not path.is_symlink() and (not path.exists() or path.is_dir() and not list(path.rglob('test*.py'))):
                if node_files:
                    node_command(name,node_files);continue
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
            if node_files:node_command('product.node',node_files)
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
