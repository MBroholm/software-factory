"""Reviewed gateway configuration and trusted-side ChatGPT authentication."""
from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
import uuid

MODEL='gpt-6.1-sol'
REASONING='low'
CLI_VERSION='0.172.0'
UPSTREAM_HOST='chatgpt.com'
UPSTREAM_PATH='/backend-api/codex/responses'


def private_bytes(path,limit):
    path=Path(path)
    if not path.is_absolute() or path.is_symlink():raise ValueError('absolute private file required')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as source:
        import stat
        st=os.fstat(source.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077 or st.st_size>limit:
            raise ValueError('owner-only bounded file required')
        data=source.read(limit+1)
    if len(data)>limit:raise ValueError('private file ceiling')
    return data


def strict_json(raw):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError('duplicate key')
            result[k]=v
        return result
    def invalid(value):raise ValueError('nonfinite number')
    try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
    except (ValueError,TypeError,UnicodeError,RecursionError):raise ValueError('invalid bounded JSON') from None


@dataclass(frozen=True)
class Config:
    deployment_id:str
    registry_path:Path
    auth_path:Path
    model:str=MODEL
    reasoning_effort:str=REASONING
    account_mode:str='chatgpt'
    cli_version:str=CLI_VERSION
    max_request_bytes:int=1024*1024
    max_response_bytes:int=8*1024*1024
    max_request_seconds:int=120
    max_concurrent:int=4
    audit_root:Path|None=None

    def __post_init__(self):
        if str(uuid.UUID(self.deployment_id))!=self.deployment_id:raise ValueError('canonical deployment UUID required')
        if (self.model,self.reasoning_effort,self.account_mode,self.cli_version)!=(MODEL,REASONING,'chatgpt',CLI_VERSION):
            raise ValueError('unsupported reviewed model/account/CLI configuration')
        for name in ('registry_path','auth_path'):
            path=Path(getattr(self,name))
            if not path.is_absolute() or path.is_symlink() or '..' in path.parts:raise ValueError('absolute private path required')
            object.__setattr__(self,name,path)
        if self.audit_root is not None:
            from .audit import private_root
            object.__setattr__(self,'audit_root',private_root(self.audit_root))
            if self.audit_root==self.registry_path or self.audit_root.is_relative_to(self.registry_path) or self.auth_path.is_relative_to(self.audit_root):
                raise ValueError('separate gateway audit authority required')
        if self.auth_path==self.registry_path or self.auth_path.is_relative_to(self.registry_path):raise ValueError('provider auth must stay outside capability registry')
        for name,maximum in [('max_request_bytes',1024*1024),('max_response_bytes',8*1024*1024),('max_request_seconds',120),('max_concurrent',4)]:
            if type(getattr(self,name))!=int or not 0<getattr(self,name)<=maximum:raise ValueError('bounded gateway limits required')

    def mapping(self):return asdict(self)

    @classmethod
    def load(cls,path):
        import tomllib
        return cls(**tomllib.loads(private_bytes(path,16384).decode()))


@dataclass(frozen=True)
class Credentials:
    access_token:str=field(repr=False)
    account_id:str=field(repr=False)

    def __post_init__(self):
        for value in (self.access_token,self.account_id):
            if not isinstance(value,str) or not 1<=len(value)<=16384 or any(c.isspace() or ord(c)<32 or ord(c)>126 for c in value):
                raise ValueError('invalid ChatGPT authentication')

    @classmethod
    def load(cls,path):
        try:
            value=strict_json(private_bytes(path,65536))
            if value.get('auth_mode')!='chatgpt':raise ValueError()
            tokens=value['tokens'];return cls(tokens['access_token'],tokens['account_id'])
        except Exception:raise ValueError('supported private ChatGPT sign-in required') from None
