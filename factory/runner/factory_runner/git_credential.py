"""Fixed-repository Git credential helper. Standard library, no task imports."""
import os
from pathlib import Path
import re
import stat
import sys


def credential(arguments,raw,environment):
    if arguments!=['get']:return ''
    if len(raw)>8192:raise ValueError('credential query ceiling')
    fields={};metadata_count=0
    for line in raw.decode('utf-8').splitlines():
        if not line:break
        key,value=line.split('=',1)
        # Git 2.46+ includes repeated protocol capability/challenge fields.
        # We advertise no extended authentication support and return only the
        # fixed username/password pair. Metadata never changes the destination.
        if key in ('capability[]','wwwauth[]'):
            metadata_count+=1
            if metadata_count>16 or not value or len(value)>1024:raise ValueError('bounded credential metadata required')
            if key=='capability[]' and value not in ('authtype','state'):raise ValueError('unsupported credential capability')
            continue
        if key in fields:raise ValueError('duplicate credential field')
        fields[key]=value
    repository=environment['FACTORY_GIT_REPOSITORY']
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repository):raise ValueError('fixed repository required')
    if (set(fields)-{'protocol','host','path','username'} or fields.get('protocol')!='https' or fields.get('host')!='github.com' or
        fields.get('path')!=repository+'.git' or fields.get('username','x-access-token')!='x-access-token'):
        raise ValueError('credential destination refused')
    path=Path(environment['FACTORY_GIT_TOKEN_FILE'])
    if not path.is_absolute() or any(p.is_symlink() for p in (path,*path.parents)):raise ValueError('fixed private token path required')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as source:
        info=os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077 or info.st_size>4096:raise ValueError('private token required')
        token=source.read(4097).decode().strip()
    if not re.fullmatch(r'[A-Za-z0-9_.-]{32,4096}',token):raise ValueError('scoped token format')
    return 'username=x-access-token\npassword='+token+'\n\n'


def main():
    try:sys.stdout.write(credential(sys.argv[1:],sys.stdin.buffer.read(8193),os.environ));return 0
    except Exception:return 1

if __name__=='__main__':raise SystemExit(main())
