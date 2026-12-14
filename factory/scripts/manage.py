"""Owner controls for the volume-based Compose factory; startup uses Compose."""
import argparse
from pathlib import Path
import subprocess
import sys

ACTIONS={'status':'compose-operational.py','inspect':'inspect-operational.py','pause':'maintenance-operational.py','stop':'compose-operational.py',
         'maintenance':'maintenance-operational.py','recover':'recover-operational.py','recover-task':'recover-task.py','bind':'bind-n8n.py','qualify':'qualify-operational.py','resume':'maintenance-operational.py','cleanup':'cleanup.py'}


def main():
    parser=argparse.ArgumentParser(description=__doc__, epilog="pause unpublishes/drains workflows and pauses the runner; pause --plan previews. resume previews; resume --apply publishes current saved versions for previously active workflows. maintenance is a compatibility alias.")
    parser.add_argument('action',choices=ACTIONS)
    if len(sys.argv)>1 and sys.argv[1] in ACTIONS:
        args=parser.parse_args(sys.argv[1:2]);remaining=sys.argv[2:]
    else:args,remaining=parser.parse_known_args()
    command=[sys.executable,str(Path(__file__).with_name(ACTIONS[args.action]))]
    if args.action in ('status','pause','resume','stop'):command.append(args.action)
    if args.action == 'pause':
        if '--plan' in remaining:
            if '--apply' in remaining: parser.error('Choose --plan or --apply')
            remaining = [arg for arg in remaining if arg != '--plan']
        elif '--apply' not in remaining:
            remaining.append('--apply')
    raise SystemExit(subprocess.run(command+remaining).returncode)


if __name__=='__main__':main()
