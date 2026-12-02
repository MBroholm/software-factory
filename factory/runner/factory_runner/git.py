"""Attributable worktrees and non-forced transport. Never discard unknown work."""
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from .contracts import canonical, digest
from .task_files import validate_bundle, export_bundle, MAX_BYTES, MAX_FILES, safe_path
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
    def path(self,p): return self.config.work_root/'tasks'/str(p['issue_number'])
    def prepare(self,p,attempt):
        origin=self.run(['remote','get-url','origin'])
        if origin!='https://github.com/'+p['repository']+'.git': raise RuntimeError('unexpected Git remote')
        if self.run(['status','--porcelain']): raise RuntimeError('dedicated checkout has unknown dirty work')
        self.run(['fetch','--no-tags','origin','main'],transport=True)
        if p['predecessor']:
            self.run(['merge-base','--is-ancestor',p['base_sha'],'FETCH_HEAD'])
        elif self.run(['rev-parse','FETCH_HEAD'])!=p['base_sha']: raise RuntimeError('base moved; fresh approval snapshot required')
        path=self.path(p); path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        private=self.config.work_root/'manifests'; private.mkdir(exist_ok=True,mode=0o700)
        manifest=p['manifest']
        if p['predecessor'] and manifest is not None:
            previous=json.loads((private/(p['predecessor']+'.json')).read_text())
            if previous['attempt']!=p['predecessor'] or previous['repository']!=p['repository'] or previous['task']!=p['issue_number'] or not path.is_dir():
                raise RuntimeError('missing attributable predecessor work')
            observed=self.snapshot({**p,'predecessor':manifest['predecessor']},p['predecessor'],persist=False)
            if observed!=manifest: raise RuntimeError('partial work changed after stopped snapshot; owner recovery required')
            self.run(['merge-base','--is-ancestor',p['base_sha'],manifest['head_sha']],path)
            if self.run(['ls-remote','--heads','origin','refs/heads/'+p['branch']],path,True):
                raise RuntimeError('question branch unexpectedly published; owner recovery required')
            metadata={**previous,'attempt':attempt,'predecessor':p['predecessor']}
            (private/(attempt+'.json')).write_text(canonical(metadata))
            return path
        if p['predecessor']:
            predecessor=p['predecessor']
            artifacts=(private/(predecessor+'.json'),self.config.work_root/'snapshots'/predecessor,
                       self.config.work_root/'attempts'/predecessor)
            if p['authorization']['kind']!='retry' or any(os.path.lexists(item) for item in artifacts):
                raise RuntimeError('missing predecessor manifest with uncertain work; owner recovery required')
        branch_ref='refs/heads/'+p['branch']
        registrations=self.run(['worktree','list','--porcelain','-z']).split('\0')
        local_ref=self.run(['for-each-ref','--format=%(refname)',branch_ref]).splitlines()
        if (os.path.lexists(path) or f'worktree {path.resolve()}' in registrations or branch_ref in local_ref
                or self.run(['ls-remote','--heads','origin',branch_ref],transport=True)):
            raise RuntimeError('existing branch/worktree requires owner recovery')
        self.run(['worktree','add','-b',p['branch'],str(path),p['base_sha']])
        metadata={'task':p['issue_number'],'repository':p['repository'],'attempt':attempt,'predecessor':p['predecessor'],
                  'branch':p['branch'],'base_sha':p['base_sha']}
        private=self.config.work_root/'manifests'; private.mkdir(exist_ok=True,mode=0o700)
        (private/(attempt+'.json')).write_text(canonical(metadata))
        return path
    def snapshot(self,p,attempt,persist=True):
        path=self.path(p); private=self.config.work_root/'snapshots'/attempt
        meta=json.loads((self.config.work_root/'manifests'/(attempt+'.json')).read_text())
        if meta['attempt']!=attempt or meta['branch']!=p['branch'] or self.run(['branch','--show-current'],path)!=p['branch']: raise RuntimeError('unknown work provenance')
        if persist: private.mkdir(parents=True,exist_ok=True,mode=0o700)
        status=self.run(['status','--porcelain=v1','--untracked-files=all'],path)
        patch=self.run(['diff','--binary','HEAD'],path)
        if persist:
            (private/'status.txt').write_text(status); (private/'changes.patch').write_text(patch)
        # Retain untracked files in the original worktree; manifest records names/hashes, no deletion.
        untracked=self.run(['ls-files','--others','--exclude-standard','-z'],path)
        hashes={}
        for name in filter(None,untracked.split('\0')):
            f=path/name
            if f.is_symlink(): raise RuntimeError('untracked symlink requires owner inspection')
            hashes[name]=hashlib.sha256(f.read_bytes()).hexdigest()
        if persist: (private/'untracked.json').write_text(canonical(hashes))
        elif hashes!=json.loads((private/'untracked.json').read_text()): raise RuntimeError('untracked partial work changed')
        return {'task':{'repository':p['repository'],'issue_number':p['issue_number']},'predecessor':p['predecessor'],'branch':p['branch'],'base_sha':p['base_sha'],'head_sha':self.run(['rev-parse','HEAD'],path),
                'status_hash':digest(status),'patch_hash':digest(patch),'artifacts':[str(private)]}
    def commit_result(self,p,manifest):
        path=self.path(p)
        if (self.run(['branch','--show-current'],path)!=p['branch']
                or self.run(['rev-parse','HEAD'],path)!=manifest['head_sha']
                or self.run(['remote','get-url','origin'],path)!='https://github.com/'+p['repository']+'.git'):
            raise RuntimeError('worktree identity changed before commit')
        self.run(['merge-base','--is-ancestor',p['base_sha'],manifest['head_sha']],path)
        if not self.run(['status','--porcelain'],path):
            return
        self.run(['add','--all','--','.'],path)
        if not self.run(['diff','--cached','--name-only'],path):
            raise RuntimeError('no staged result to commit')
        self.run(['-c','core.hooksPath=/dev/null','-c','commit.gpgsign=false',
                  '-c','user.name=Factory Agent','-c','user.email=factory-agent@users.noreply.github.com',
                  'commit','-m',f"Complete approved task #{p['issue_number']}"],path)

    def validate_push_candidate(self,p,manifest):
        path=self.path(p)
        if self.run(['remote','get-url','origin'],path)!='https://github.com/'+p['repository']+'.git': raise RuntimeError('remote changed during agent execution')
        if self.run(['branch','--show-current'],path)!=p['branch']: raise RuntimeError('branch changed')
        if self.run(['status','--porcelain'],path): raise RuntimeError('done left uncommitted work; retained')
        head=self.run(['rev-parse','HEAD'],path)
        if head!=manifest['head_sha'] or head==p['base_sha'] or not self.run(['diff','--name-only',p['base_sha'],head],path): raise RuntimeError('no diff or changed head')
        self.run(['merge-base','--is-ancestor',p['base_sha'],head],path)
        return head

    def push(self,p,attempt,manifest,dispatch):
        path=self.path(p)
        head=self.validate_push_candidate(p,manifest)
        if self.run(['ls-remote','--heads','origin','refs/heads/'+p['branch']],path,True): raise RuntimeError('remote branch exists; hold for attribution')
        args = ['git','push','origin',head+':refs/heads/'+p['branch']]
        with dispatch() as allowed:
            if not allowed:
                return None
            remaining = self.remaining()
            process = subprocess.Popen(args,cwd=path,env=self.env(True),
                                       stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        with process:
            try:
                status = process.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
        if status:
            raise RuntimeError('Git operation failed: push')
        remote=self.run(['ls-remote','--heads','origin','refs/heads/'+p['branch']],path,True)
        if remote.split()[0]!=head: raise RuntimeError('push readback mismatch')
        return head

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
        if observed.stdout:raise ValueError('existing remote branch requires attribution; no overwrite')
        store.require_exact(candidate)
        with dispatch() as allowed:
            if not allowed:return None
            budget=self.remaining()
            process=subprocess.Popen([*args,'push',remote,head+':refs/heads/'+p['branch']],env=env,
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

    def candidate(self,base_sha,bundle,receipt,*,attempt,repository,issue,predecessor):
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
        sha=self.run(['commit-tree',tree_id,'-p',base_sha],('Approved task #'+str(issue)+'\n').encode()).decode().strip()
        # Keep immutable candidates reachable across ordinary Git maintenance.
        # The opaque ref name cannot be selected by task-provided branch syntax.
        self.run(['update-ref','refs/factory/candidates/'+digest(attempt),sha,'0'*40])
        return {'attempt_id':attempt,'repository':repository,'issue':issue,'branch':'issue-'+str(issue),
                'approved_base_sha':base_sha,'predecessor':predecessor,'baseline_manifest':original,
                'candidate_sha':sha,'tree_id':tree_id,'manifest':receipt['manifest'],
                'content_hash':digest(receipt['manifest']),'import_receipt':receipt,'git_dir':str(self.git_dir)}


class ScopedGitTransport(Git):
    """Advanced Git transport owns only the separate fixed-repository Git role."""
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
