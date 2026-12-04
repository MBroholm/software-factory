"""Preview or expire old released-job payloads in the current Compose deployment."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from factory.setup.deployment import metadata_path
from factory.setup.retention import expire, plan, private, validate_container


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--older-than-days', type=int, default=7)
    p.add_argument('--apply', action='store_true')
    p.add_argument('--verbose', action='store_true', help='Show full job IDs, paths and file identities')
    a = p.parse_args()
    v = json.loads(metadata_path().read_bytes())
    root = private(v['root'])
    docker = ['docker', '--context', 'factory-isolated']
    def run(args):
        return subprocess.check_output(docker + args, text=True, stderr=subprocess.PIPE, timeout=30)
    def inspect_container(job):
        id = job['container_id']
        if not id:
            return False
        # List exact immutable ID first; absence makes a repeated cleanup harmless.
        ids = run(['ps', '-aq', '--no-trunc', '--filter', 'id=' + id]).split()
        if not ids:
            return False
        if ids != [id]:
            raise ValueError('Ambiguous container identity')
        try:
            c = json.loads(run(['inspect', id]))[0]
        except subprocess.CalledProcessError:
            if not run(['ps', '-aq', '--no-trunc', '--filter', 'id=' + id]).split(): return False
            raise
        validate_container(job, c)
        return True
    if not a.apply:
        report = plan(root, v['deployment_id'], a.older_than_days)
        for job in report['jobs']:
            job['container_present'] = inspect_container(job)
        if a.verbose:
            print(json.dumps({'applied': False, **report}))
        else:
            attempts = len({j['attempt_id'] for j in report['jobs']})
            containers = sum(j['container_present'] for j in report['jobs'])
            print(f"Preview: {attempts} attempts, {containers} stopped containers, {report['payload_bytes']/1048576:.1f} MiB in bundles/logs (age >= {a.older_than_days} days).")
            print('Nothing removed. Use --verbose for details.')
        return
    # Coordinate with initialization and the runner controller. Never stop an active
    # deployment as a side effect of asking for cleanup.
    descriptors = []
    try:
        for path in (root / '.initialize.lock', root / 'runner-state/ledger.sqlite3.controller.lock'):
            private(path)
            fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
            descriptors.append(fd)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        running = run(['ps', '-q', '--filter', 'label=com.docker.compose.project=' + v['project']]).strip()
        if running:
            raise ValueError('Stop Compose control services before applying cleanup; preview is safe while running')
        report = plan(root, v['deployment_id'], a.older_than_days)
        for job in report['jobs']:
            inspect_container(job)
        def remove(job):
            if inspect_container(job):
                run(['rm', job['container_id']])  # no --force and no --volumes
        expire(root, report, remove)
        print(json.dumps({'applied': True, 'jobs': len(report['jobs']),
                          'payload_bytes_removed': report['payload_bytes'],
                          'history_preserved': True, 'services_started': False}))
    finally:
        for fd in reversed(descriptors):
            os.close(fd)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, BlockingIOError) as error:
        raise SystemExit(str(error))
