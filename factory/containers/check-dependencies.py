"""Reject source lock updates that the packaged dependency layer cannot satisfy."""
from importlib.metadata import PackageNotFoundError,version
from pathlib import Path
import re
import sys


def check(path):
    errors=[]
    for line in Path(path).read_text().splitlines():
        match=re.match(r'^([A-Za-z0-9_.-]+)==([^\s\\]+)',line)
        if not match:continue
        name,expected=match.groups()
        try:actual=version(name)
        except PackageNotFoundError:actual='missing'
        if actual!=expected:errors.append(f'{name}: expected {expected}, packaged {actual}')
    if errors:raise ValueError('Refresh the dependency image release for this lock: '+'; '.join(errors))


if __name__=='__main__':check(sys.argv[1])
