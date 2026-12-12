"""Owner controls for the volume-based Compose factory; startup uses Compose."""
import argparse
from pathlib import Path
import subprocess
import sys

ACTIONS={'status':'compose-operational.py','inspect':'compose-operational.py','pause':'compose-operational.py','stop':'compose-operational.py',
         'maintenance':'maintenance-operational.py','recover':'recover-operational.py','bind':'bind-n8n.py','qualify':'qualify-operational.py','resume':'resume-operational.py','cleanup':'cleanup.py'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=ACTIONS)
    if len(sys.argv)>1 and sys.argv[1] in ACTIONS:
        args=parser.parse_args(sys.argv[1:2]);remaining=sys.argv[2:]
    else:args,remaining=parser.parse_known_args()
    command=[sys.executable,str(Path(__file__).with_name(ACTIONS[args.action]))]
    if args.action in ('status','inspect','pause','stop'):command.append(args.action)
    if args.action=='resume' and '--apply' in remaining and '--owner-record' not in remaining:
        command+=['--owner-record','Owner requested resume of this Compose deployment']
    raise SystemExit(subprocess.run(command+remaining).returncode)


if __name__=='__main__':main()
