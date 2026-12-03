"""Owner maintenance of the prepared real-repository deployment; never activates workflows."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name('recycle-test.py')),init_globals={"FACTORY_DEPLOYMENT_MODE":"operational"},run_name="__main__")
