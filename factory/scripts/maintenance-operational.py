"""Owner maintenance plans; --apply changes only bound publication/admission state."""
from pathlib import Path
import sys
import subprocess
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from factory.setup.maintenance import main

if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit('Maintenance stopped: ' + str(error)) from None
    except subprocess.SubprocessError:
        raise SystemExit('Maintenance stopped: prerequisite command failed. Inspect the retained receipt and command output before retrying.') from None
