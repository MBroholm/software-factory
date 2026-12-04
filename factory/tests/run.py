"""One command for all repeatable offline checks; see factory/tests/README.md."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from factory.verification.regression import main

if __name__=='__main__':raise SystemExit(main())
