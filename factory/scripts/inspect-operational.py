"""Read retained factory state and explain recovery blockers without changing it."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.setup.inspection import main

if __name__ == '__main__':
    main()
