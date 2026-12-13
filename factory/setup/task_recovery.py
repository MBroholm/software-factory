"""Owner launcher for packaged failed-task recovery; no uploaded Python source."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import uuid

from .deployment import metadata_path
from .maintenance import Runtime
from .recovery import private_json

REPO = Path(__file__).resolve().parents[2]
KINDS = ('not-started', 'failure-publication', 'refinement-lease')
MAX_METADATA = 256 * 1024


def arguments(argv=None, *, kind=None):
    parser = argparse.ArgumentParser(description=__doc__)
    if kind is None: parser.add_argument('kind', choices=KINDS)
    elif kind in KINDS: parser.set_defaults(kind=kind)
    else: parser.error('Unknown recovery kind')
    parser.add_argument('--attempt')
    parser.add_argument('--execution')
    parser.add_argument('--issue', type=int)
    parser.add_argument('--previous-execution')
    parser.add_argument('--failed-execution')
    parser.add_argument('--owner-record', required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args(argv)
    if not 1 <= len(args.owner_record.strip()) <= 512: parser.error('Bounded nonempty owner record required')
    if args.kind == 'refinement-lease':
        if args.issue is None or not 1 <= args.issue <= 2**53-1:
            parser.error('refinement-lease requires positive --issue')
        ids = (args.previous_execution, args.failed_execution)
        if not all(id and id.isascii() and id.isdigit() for id in ids) or ids[0] == ids[1]:
            parser.error('Distinct numeric --previous-execution and --failed-execution required')
        if args.attempt is not None or args.execution is not None:
            parser.error('refinement-lease does not accept coding-attempt flags')
    else:
        if args.issue is not None or args.previous_execution is not None or args.failed_execution is not None:
            parser.error('Refinement execution/issue flags require refinement-lease')
        try:
            if not args.attempt or str(uuid.UUID(args.attempt)) != args.attempt: raise ValueError()
        except ValueError: parser.error('Canonical attempt UUID required')
        if args.kind == 'failure-publication':
            if not args.execution or not args.execution.isascii() or not args.execution.isdigit():
                parser.error('failure-publication requires exact numeric --execution')
        elif args.execution is not None:
            parser.error('--execution is only for failure-publication')
    return args


def launch(args):
    v = private_json(metadata_path())
    if v['repository'] != 'MBroholm/software-factory' or v['project'] != 'software-factory':
        raise ValueError('Exact operational deployment required')
    subprocess.run([sys.executable, str(REPO/'factory/scripts/compose-operational.py'), 'status'],
                   check=True, stdout=subprocess.DEVNULL, timeout=30)
    runtime = Runtime(v)
    if args.kind == 'refinement-lease':
        snapshot = runtime.n8n(execution_ids=[args.previous_execution, args.failed_execution])
    else:
        snapshot = runtime.n8n(execution_id=args.execution)
    metadata = {'workflows': snapshot['workflows'], 'rows': snapshot['guard'],
                'writers': snapshot['active']}
    if args.kind == 'refinement-lease':
        failed = snapshot.get('selected_executions', [])
        if (len(failed) != 2 or {str(e['id']) for e in failed} != {args.previous_execution, args.failed_execution} or
                any(e['status'] != 'error' or e['workflowId'] != v['workflow_ids']['refine'] for e in failed)):
            raise ValueError('Both exact failed Refine executions required')
        metadata['failed'] = failed
    elif args.kind == 'failure-publication':
        failed = snapshot.get('failed')
        if not failed or str(failed['id']) != args.execution or failed['workflowId'] != v['workflow_ids']['collect'] or failed['status'] != 'error':
            raise ValueError('Exact failed Collect execution required')
        metadata.update(failed=failed, collect_workflow_id=v['workflow_ids']['collect'])
    encoded = json.dumps(metadata)
    if len(encoded.encode()) > MAX_METADATA: raise ValueError('n8n snapshot exceeds recovery bound; inspect and drain executions first')
    command = [*runtime.compose, 'exec', '-T', 'runner', 'python', '-m', 'factory_runner.task_recovery',
               args.kind, '--owner-record', args.owner_record]
    if args.kind == 'refinement-lease':
        command += ['--issue', str(args.issue), '--previous-execution', args.previous_execution, '--failed-execution', args.failed_execution]
    else:
        command += ['--attempt', args.attempt]
    if args.execution is not None: command += ['--execution', args.execution]
    if args.apply: command.append('--apply')
    result = subprocess.run(command, input=encoded, capture_output=True, text=True,
                            timeout={'not-started':90, 'failure-publication':60, 'refinement-lease':30}[args.kind])
    if result.returncode:
        if 'no module named factory_runner.task_recovery' in result.stderr.lower():
            raise ValueError('Installed runner lacks packaged task recovery; rebuild/qualify the reviewed package before use')
        if 'argument kind: invalid choice' in result.stderr.lower():
            raise ValueError('Installed runner does not support this recovery kind; rebuild/qualify the reviewed package before use')
        last = (result.stderr.strip().splitlines() or [''])[-1]
        if last.startswith(('Task recovery refused', 'Task recovery stopped')):
            raise ValueError(last)
        raise ValueError('Installed recovery failed; inspect original records/package before retrying')
    try: return json.loads(result.stdout)
    except ValueError:
        raise ValueError('Recovery result unreadable; inspect original writes before retrying') from None


def main(kind=None):
    args = arguments(kind=kind)
    try: print(json.dumps(launch(args)))
    except (ValueError, OSError) as error:
        raise SystemExit('Task recovery stopped: ' + str(error)) from None
    except subprocess.SubprocessError:
        raise SystemExit('Task recovery stopped: prerequisite failed or timed out; inspect original records before retrying.') from None
