"""Attributable candidates and verified fast-forward transport with exact leases."""
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from .contracts import canonical, digest
from factory.executor.task_files import validate_bundle, export_bundle, MAX_BYTES, MAX_FILES, safe_path
import re
import tempfile
import signal

class Git:
    def __init__(self,config): self.config=config
    def env(self,transport=False):
        e={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':str(self.config.work_root),'LANG':'C.UTF-8','GIT_TERMINAL_PROMPT':'0',
           'GIT_CONFIG_COUNT':'1','GIT_CONFIG_KEY_0':'credential.helper','GIT_CONFIG_VALUE_0':str(self.config.git_helper) if transport else ''}
        return e
    def remaining(self):
        remaining=min(60,self.deadline-time.monotonic()) if getattr(self,'deadline',None) else 60
        if remaining<=0:raise TimeoutError('Git observation budget exhausted')
        return remaining

    def run(self,args,path=None,transport=False,check=True):
        r=subprocess.run(['git',*args],cwd=path or self.config.checkout,env=self.env(transport),capture_output=True,timeout=self.remaining())
        if check and r.returncode: raise RuntimeError('Git operation failed: '+args[0])
        return r.stdout.decode('utf-8',errors='strict').rstrip('\n')



    def push_candidate(self,p,candidate,dispatch):
        """Push an immutable bare-store candidate, with runner-only credentials."""
        store=CandidateRepository(candidate['git_dir'],deadline=getattr(self,'deadline',None));head=store.require_exact(candidate)
        if candidate['repository']!=p['repository'] or candidate['branch']!=p['branch']:
            raise ValueError('candidate transport target mismatch')
        remote='https://github.com/'+p['repository']+'.git'
        env=self.env(True)
        env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
        args=['git','--no-replace-objects','--git-dir',candidate['git_dir'],'-c','core.hooksPath=/dev/null',
              '-c','protocol.ext.allow=never']
        observed=subprocess.run([*args,'ls-remote','--heads',remote,'refs/heads/'+p['branch']],
            env=env,capture_output=True,timeout=self.remaining(),check=True)
        review=p.get('review')
        lease=[]
        if review:
            expected=review['head_sha']
            if observed.stdout.decode().split()!=[expected,'refs/heads/'+p['branch']]:raise ValueError('review branch changed; no overwrite')
            store.run(['merge-base','--is-ancestor',expected,head])
            # The lease enforces compare-and-swap, including remote rewinds.
            # Proven ancestry above means the permitted update cannot rewrite history.
            lease=['--force-with-lease=refs/heads/'+p['branch']+':'+expected]
        elif observed.stdout:raise ValueError('existing remote branch requires attribution; no overwrite')
        store.require_exact(candidate)
        with dispatch() as allowed:
            if not allowed:return None
            budget=self.remaining()
            process=subprocess.Popen([*args,'push',*lease,remote,head+':refs/heads/'+p['branch']],env=env,
                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        try:
            if process.wait(timeout=budget)!=0:raise RuntimeError('candidate push failed')
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGKILL);process.wait();raise
        readback=subprocess.run([*args,'ls-remote','--heads',remote,'refs/heads/'+p['branch']],
            env=env,capture_output=True,timeout=self.remaining(),check=True)
        if readback.stdout.decode().split()[0]!=head:raise ValueError('exact candidate push readback mismatch')
        return head


class CandidateRepository:
    """Trusted Git object store; task files never become Git configuration."""
    def __init__(self,git_dir,*,deadline=None):
        self.git_dir=Path(git_dir)
        self.deadline=deadline
        if not self.git_dir.is_absolute() or any(p.is_symlink() for p in (self.git_dir,*self.git_dir.parents)):
            raise ValueError('trusted absolute Git directory required')
        if self.run(['rev-parse','--is-bare-repository']).strip()!=b'true':raise ValueError('private bare object store required')

    def run(self,args,input=None):
        env={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':str(self.git_dir),'LANG':'C.UTF-8',
             'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0',
             'GIT_AUTHOR_NAME':'Factory Runner','GIT_AUTHOR_EMAIL':'factory@users.noreply.github.com',
             'GIT_COMMITTER_NAME':'Factory Runner','GIT_COMMITTER_EMAIL':'factory@users.noreply.github.com'}
        options=['--no-replace-objects','--git-dir',str(self.git_dir),'-c','core.hooksPath=/dev/null',
                 '-c','core.fsmonitor=false','-c','core.attributesFile=/dev/null','-c','credential.helper=',
                 '-c','protocol.ext.allow=never','-c','commit.gpgsign=false','-c','gc.auto=0','-c','maintenance.auto=false']
        budget=30 if self.deadline is None else min(30,self.deadline-time.monotonic())
        if budget<=0:raise TimeoutError('candidate preparation deadline exhausted')
        result=subprocess.run(['git',*options,*args],input=input,env=env,capture_output=True,timeout=budget)
        if result.returncode:raise ValueError('trusted Git plumbing failed: '+args[0])
        if len(result.stdout)>MAX_BYTES:raise ValueError('Git observation too large')
        return result.stdout

    def _sha(self,value):
        if not isinstance(value,str) or not re.fullmatch(r'[a-f0-9]{40}',value):raise ValueError('exact Git SHA required')
        return value

    def empty_base(self):
        """Disposable fixture bootstrap; operational callers supply approved SHA."""
        tree=self.run(['mktree'],b'').decode().strip()
        return self.run(['commit-tree',tree],b'Fixture baseline\n').decode().strip()

    def export(self,sha):
        self._sha(sha)
        tree=self.run(['rev-parse',sha+'^{tree}']).decode().strip();self._sha(tree)
        raw=self.run(['ls-tree','-r','-t','-z',tree])
        records=raw.split(b'\0');total=0
        if len(records)>MAX_FILES+1:raise ValueError('Git tree file limit exceeded')
        with tempfile.TemporaryDirectory(prefix='factory-candidate-') as folder:
            root=Path(folder);links=[]
            for row in filter(None,records):
                metadata,name=row.split(b'\t',1);mode,kind,oid=metadata.decode().split()
                name=name.decode('utf-8');safe_path(name);self._sha(oid)
                path=root/name
                if mode=='040000' and kind=='tree':path.mkdir(parents=True,exist_ok=True)
                elif mode in ('100644','100755','120000') and kind=='blob':
                    size=int(self.run(['cat-file','-s',oid]));total+=size
                    if total>MAX_BYTES:raise ValueError('Git source export too large')
                    content=self.run(['cat-file','blob',oid])
                    if len(content)!=size:raise ValueError('Git blob size mismatch')
                    path.parent.mkdir(parents=True,exist_ok=True)
                    if mode=='120000':links.append((path,content.decode('utf-8')))
                    else:path.write_bytes(content);path.chmod(0o755 if mode=='100755' else 0o644)
                else:raise ValueError('submodule or unsupported Git file type')
            for path,target in links:path.symlink_to(target)
            return export_bundle(root)

    def manifest(self,sha):return self.export(sha)[1]['manifest']

    def require_exact(self,candidate):
        sha=self._sha(candidate['candidate_sha'])
        tree=self.run(['rev-parse',sha+'^{tree}']).decode().strip()
        if tree!=candidate['tree_id'] or digest(self.manifest(sha))!=candidate['content_hash']:
            raise ValueError('committed candidate changed after verification')
        return sha

    def candidate(self,base_sha,bundle,receipt,*,attempt,repository,issue,predecessor,parent_sha=None):
        self._sha(base_sha)
        entries=validate_bundle(bundle,receipt)
        original=self.manifest(base_sha)
        def tree(prefix=''):
            children={}
            for name,(mode,kind,content) in entries.items():
                if not name.startswith(prefix):continue
                relative=name[len(prefix):];leaf=relative.split('/')[0]
                if '/' in relative or kind=='directory':children[leaf]=('040000','tree',None)
                elif kind=='file':children[leaf]=('100755' if mode==0o755 else '100644','blob',content)
                elif kind=='symlink':children[leaf]=('120000','blob',content.encode())
            records=[]
            for leaf,(mode,kind,content) in sorted(children.items()):
                oid=tree(prefix+leaf+'/') if kind=='tree' else self.run(['hash-object','-w','--stdin'],content).decode().strip()
                records.append((mode+' '+kind+' '+oid+'\t'+leaf).encode()+b'\0')
            return self.run(['mktree','-z'],b''.join(records)).decode().strip()
        tree_id=tree()
        if parent_sha is not None:
            self._sha(parent_sha);self.run(['merge-base','--is-ancestor',base_sha,parent_sha])
        sha=self.run(['commit-tree',tree_id,'-p',parent_sha or base_sha],('Approved task #'+str(issue)+'\n').encode()).decode().strip()
        # Keep immutable candidates reachable across ordinary Git maintenance.
        # The opaque ref name cannot be selected by task-provided branch syntax.
        self.run(['update-ref','refs/factory/candidates/'+digest(attempt),sha,'0'*40])
        return {'attempt_id':attempt,'repository':repository,'issue':issue,'branch':'issue-'+str(issue),
                'approved_base_sha':base_sha,'predecessor':predecessor,'baseline_manifest':original,
                'candidate_sha':sha,'tree_id':tree_id,'manifest':receipt['manifest'],
                'content_hash':digest(receipt['manifest']),'import_receipt':receipt,'git_dir':str(self.git_dir)}


class ScopedGitTransport(Git):
    """Factory Git transport owns only the separate fixed-repository Git role."""
    def __init__(self,config):
        from types import SimpleNamespace
        self.repository=config.repository;self.token_file=config.credentials['github_git']
        super().__init__(SimpleNamespace(work_root=config.paths['work'],checkout=config.paths['checkout'],git_helper=None))
    def env(self,transport=False):
        env=super().env(False)
        env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null',GIT_ALLOW_PROTOCOL='https')
        if transport:
            import shlex,sys
            helper='!'+shlex.quote(sys.executable)+' '+shlex.quote(str(Path(__file__).with_name('git_credential.py')))
            env.update(GIT_CONFIG_COUNT='4',GIT_CONFIG_KEY_1='credential.helper',GIT_CONFIG_VALUE_1=helper,
                GIT_CONFIG_KEY_2='credential.useHttpPath',GIT_CONFIG_VALUE_2='true',
                GIT_CONFIG_KEY_3='http.followRedirects',GIT_CONFIG_VALUE_3='false',
                FACTORY_GIT_REPOSITORY=self.repository,FACTORY_GIT_TOKEN_FILE=str(self.token_file))
        return env

    def fetch_base(self,p,candidates):
        """Import only the independently approved commit into the private store.

        Bare Git object reads never check out or execute task code. The source
        is the configured HTTPS repository; task input cannot choose a remote,
        helper, Git option or local path. Publication uses a separate guarded call.
        """
        if p.get('repository')!=self.repository or not isinstance(p.get('base_sha'),str) or not re.fullmatch('[a-f0-9]{40}',p['base_sha']):
            raise ValueError('fixed repository and approved commit required')
        sha=p['base_sha'];store=candidates.git_dir
        previous=self.deadline if hasattr(self,'deadline') else None
        self.deadline=candidates.deadline
        try:
            try:existing=candidates.run(['rev-parse','--verify',sha+'^{commit}']).decode().strip()
            except ValueError:existing=None
            if existing is None:
                self.run(['--git-dir',str(store),'-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false',
                    'fetch','--no-tags','--no-recurse-submodules','--no-write-fetch-head',
                    'https://github.com/'+self.repository+'.git',sha],path=store,transport=True)
                existing=candidates.run(['rev-parse','--verify',sha+'^{commit}']).decode().strip()
            if existing!=sha:raise ValueError('approved commit identity mismatch')
            candidates.run(['update-ref','refs/factory/bases/'+sha,sha])
            return sha
        finally:self.deadline=previous
