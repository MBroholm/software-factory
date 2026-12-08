"""Recover existing storage and restart paused; never provision or reset history."""
from pathlib import Path
import sys
import subprocess
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.setup.recovery import main

if __name__ == '__main__':
    try:
        main()
    except ValueError as error:
        raise SystemExit('Recovery stopped: ' + str(error)) from None
    except (OSError, subprocess.SubprocessError):
        raise SystemExit('Recovery stopped: prerequisite command failed. Storage and history are retained; inspect its output before retrying.') from None
