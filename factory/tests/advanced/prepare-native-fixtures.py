"""Prepare synthetic legacy and advanced collector parameter contexts, no live services."""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse-existing',action='store_true',help='Reuse existing legacy contexts for regression replay')
    args=parser.parse_args()
    if not args.reuse_existing:
        subprocess.run(['node','factory/tests/check-runner-workflows.cjs','--native-fixtures'],
                       env={**os.environ,'FACTORY_TEST_PYTHON':sys.executable},check=True,timeout=300)
    folder=Path('factory/local/runner-native');legacy=folder/'collect-expressions.json'
    original=json.loads(legacy.read_text());graph=json.loads(Path('factory/workflows/collect.json').read_text())
    sys.path.insert(0,str(Path('factory/runner/tests').resolve()))
    from test_advanced_worker import AdvancedJourney
    case=AdvancedJourney();case.setUp()
    try:
        attempt=case.run_attempt();generated=[]
        for fixture in original['fixtures']:
            if fixture['node'] not in ('Release task reservation','Journal QA state','Release Waiting reservation'):continue
            if fixture['path'] not in ('jsonBody','url'):continue
            current=copy.deepcopy(fixture)
            slot=current['runData']['Read runner slot'][0]['data']['main'][0][0]['json']['body']
            old=slot['attempt_id'];slot['attempt_id']=attempt['id'];slot['generation']=1
            current['runData']['Read attempt'][0]['data']['main'][0][0]['json']['body']=attempt
            if current['path']=='url':
                current['expected']=current['expected'].replace('/v1/','/v2/').replace(old,attempt['id'])
            elif current['node'].startswith('Release '):
                current['expected']['generation']=1
                current['expected']['stopped_proof']=attempt['result']['stopped_proof']
                current['expected']['stopped_proofs']=attempt['result']['stopped_proofs']
            generated.append(current)
        if not generated:raise ValueError('No advanced route/release branch fixtures')
        original['graph']=graph;legacy.write_text(json.dumps(original))
        (folder/'advanced-collect-expressions.json').write_text(json.dumps({'graph':graph,'fixtures':generated}))
        print('Prepared',len(generated),'advanced route/release branch fixtures; no workflow imports or HTTP calls.')
    finally:case.doCleanups()


if __name__=='__main__':main()
