"""Fetch main and activate immutable, validated snapshots without changing the checkout."""
import json
import os
import re
import shutil
import subprocess
import tarfile
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from knowledge import Knowledge, ROOT, CACHE

INTERVAL=3600


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    pending=path.with_suffix('.tmp')
    pending.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    pending.replace(path)


def git(*args,timeout=90):
    executable=shutil.which('git') or r'C:\Program Files\Git\cmd\git.exe'
    env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='never')
    result=subprocess.run([executable,'-C',str(ROOT),*args],text=True,encoding='utf-8',capture_output=True,
                          timeout=timeout,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:
        # Never include remote stderr, which can contain authentication material.
        raise RuntimeError('Git '+args[0]+' failed. Check repository access and connectivity; the previous snapshot remains active.')
    return result.stdout.strip()


def snapshot(commit):
    if not re.fullmatch(r'[0-9a-f]{40}',commit):raise ValueError('Invalid source revision.')
    parent=CACHE/'snapshots-v2';parent.mkdir(parents=True,exist_ok=True)
    target=parent/commit
    if (target/'snapshot.json').exists():return target
    # Extract only inputs the assistant uses, including the latest cumulative dossier.
    dossiers=git('ls-tree','-r','--name-only',commit,'--','inbox/dossiers').splitlines()
    latest=sorted(p for p in dossiers if p.endswith('.json'))[-1]
    candidates=['data','analysis','reports','research_notes','docs','store/queries','README.md','SPEC.md','inbox/runs','site','make_pub.py','tools/build_raw_graph.py',latest]
    paths=[p for p in candidates if git('ls-tree',commit,'--',p)]
    staging=parent/(commit+'-pending-'+uuid.uuid4().hex[:8]);staging.mkdir()
    archive=staging/'source.tar'
    git('archive','--format=tar','--output='+str(archive),commit,'--',*paths)
    with tarfile.open(archive) as source:
        # No links, device files, absolute paths, or traversal paths may enter a snapshot.
        members=source.getmembers()
        for member in members:
            dest=(staging/member.name).resolve()
            if not dest.is_relative_to(staging.resolve()) or not (member.isfile() or member.isdir()):
                raise ValueError('Unsafe archive entry; snapshot was not activated.')
        source.extractall(staging,members=members,filter='data')
    archive.unlink()
    atomic_json(staging/'snapshot.json',{'commit':commit,'created':utcnow()})
    staging.rename(target)
    return target


def load_active():
    try:
        commit=json.loads((CACHE/'active-snapshot.json').read_text())['commit']
        if not re.fullmatch(r'[0-9a-f]{40}',commit):raise ValueError('Invalid cached revision')
        root=snapshot(commit)
        if (root/'snapshot.json').exists():
            return Knowledge(root,CACHE/'builds'/commit,commit)
    except (OSError,ValueError,KeyError):pass
    return Knowledge()


class Refresh:
    def __init__(self,server,fetch=git,make_snapshot=snapshot,factory=Knowledge,cache=CACHE):
        self.server=server;self.fetch=fetch;self.make_snapshot=make_snapshot;self.factory=factory;self.cache=Path(cache)
        self.lock=threading.RLock();self.stop_event=threading.Event();self.running=False
        self.state={'status':'unchecked','last_checked':None,'last_success':None,'upstream_commit':None,'error':'','interval_seconds':INTERVAL}
        try:self.state.update(json.loads((self.cache/'freshness.json').read_text(encoding='utf-8')))
        except (OSError,ValueError):pass
        self.state['status']='unchecked';self.state['error']=''

    def status(self):
        with self.lock:
            value={**self.state,'running':self.running,'active_commit':self.server.kb.commit}
        checked=value.get('last_checked')
        value['check_overdue']=not checked or time.time()-datetime.fromisoformat(checked).timestamp()>INTERVAL*2
        return value

    def trigger(self):
        with self.lock:
            if self.running:return False
            self.running=True;self.state.update(status='checking',error='')
        threading.Thread(target=self.check,daemon=True,name='ueno-refresh').start()
        return True

    def check(self):
        try:
            self.fetch('fetch','--no-tags','origin','main')
            commit=self.fetch('rev-parse','FETCH_HEAD')
            if not re.fullmatch(r'[0-9a-f]{40}',commit):raise ValueError('Invalid remote revision')
            with self.lock:self.state.update(last_checked=utcnow(),upstream_commit=commit)
            # First activation also isolates the current checkout from future edits.
            if commit!=self.server.kb.commit or self.server.kb.root==ROOT:
                with self.lock:self.state['status']='building'
                root=self.make_snapshot(commit)
                candidate=self.factory(root,self.cache/'builds'/commit,commit)
                if not candidate.stats()['quads'] or not candidate.stats()['evidence']:
                    raise ValueError('The new snapshot is empty; the previous snapshot remains active.')
                atomic_json(self.cache/'active-snapshot.json',{'commit':commit})
                self.server.kb=candidate
            with self.lock:
                self.state.update(status='current',last_success=utcnow(),error='')
                atomic_json(self.cache/'freshness.json',self.state)
        except Exception as exc:
            with self.lock:
                self.state.update(status='error',error=str(exc)[:400] if isinstance(exc,(ValueError,RuntimeError)) else
                                  'Refresh failed ('+type(exc).__name__+'). The previous snapshot remains active; check local logs or repository access.')
                try:atomic_json(self.cache/'freshness.json',self.state)
                except OSError:pass
        finally:
            with self.lock:self.running=False

    def start(self):
        def schedule():
            self.trigger()
            while not self.stop_event.wait(INTERVAL):self.trigger()
        threading.Thread(target=schedule,daemon=True,name='ueno-refresh-schedule').start()

    def stop(self):self.stop_event.set()
