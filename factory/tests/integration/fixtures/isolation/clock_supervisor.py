"""Trusted native clock seam; never changes the host or container system clock."""
from pathlib import Path
import runpy
import sys
import time

module=runpy.run_path('/opt/factory/supervisor.py')
original=module['Deadline'];started=time.monotonic();wall=time.time

def shifted(context):
    return original(context,wall=lambda:wall()+(5 if time.monotonic()-started>.6 else 0))

module['run'].__globals__['Deadline']=shifted
code,receipt=module['run'](module['private_json'](Path('/run/factory/job.json')))
sys.exit(code)
