"""Compatibility entry for owner task recovery; verification is the default."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.setup.task_recovery import main

if __name__ == '__main__':
    main('failure-publication')
