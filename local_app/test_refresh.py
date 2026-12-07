import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from refresh import Refresh
from knowledge import ROOT


class Snapshot:
    def __init__(self,commit,root=ROOT):self.commit=commit;self.root=root
    def stats(self):return {'quads':5,'evidence':7}


class RefreshTests(unittest.TestCase):
    def test_failure_retains_snapshot_and_same_commit_retries(self):
        with tempfile.TemporaryDirectory(prefix='ueno-refresh-test-') as folder:
            cache=Path(folder);old=Snapshot('a'*40);server=SimpleNamespace(kb=old)
            calls=[]
            def fetch(*args):
                calls.append(args)
                return 'b'*40 if args[0]=='rev-parse' else ''
            def fail(*args):raise ValueError('Build rejected')
            refresh=Refresh(server,fetch,lambda c:cache/c,fail,cache)
            refresh.check()
            self.assertIs(server.kb,old)
            self.assertEqual(refresh.status()['status'],'error')
            self.assertFalse((cache/'active-snapshot.json').exists())
            refresh.factory=lambda root,build,c:Snapshot(c,root)
            refresh.check()
            self.assertEqual(server.kb.commit,'b'*40)
            self.assertEqual(refresh.status()['status'],'current')
            self.assertEqual(json.loads((cache/'active-snapshot.json').read_text())['commit'],'b'*40)
            self.assertTrue(all(c[0] in ('fetch','rev-parse') for c in calls))
            self.assertIsNot(server.kb,old)
            self.assertEqual(old.commit,'a'*40)  # existing questions retain their original snapshot

    def test_network_failure_does_not_claim_current(self):
        with tempfile.TemporaryDirectory(prefix='ueno-refresh-test-') as folder:
            server=SimpleNamespace(kb=Snapshot('a'*40))
            def fail(*args):raise RuntimeError('Git fetch failed')
            refresh=Refresh(server,fetch=fail,cache=Path(folder))
            refresh.check()
            self.assertEqual(refresh.status()['status'],'error')
            self.assertIsNone(refresh.status()['last_checked'])
            self.assertTrue(refresh.status()['check_overdue'])
            self.assertEqual(server.kb.commit,'a'*40)

    def test_concurrent_refreshes_coalesce(self):
        with tempfile.TemporaryDirectory(prefix='ueno-refresh-test-') as folder:
            gate=threading.Event();entered=threading.Event();cache=Path(folder)
            server=SimpleNamespace(kb=Snapshot('a'*40,cache/'snapshot'))
            def fetch(*args):
                if args[0]=='fetch':entered.set();gate.wait(5)
                return 'a'*40
            refresh=Refresh(server,fetch=fetch,cache=cache)
            self.assertTrue(refresh.trigger());self.assertTrue(entered.wait(2))
            self.assertFalse(refresh.trigger());gate.set()
            # Wait for the actual worker, avoiding arbitrary sleeps.
            for thread in threading.enumerate():
                if thread.name=='ueno-refresh':thread.join(5)
            self.assertFalse(refresh.status()['running'])
            self.assertEqual(refresh.status()['status'],'current')


if __name__=='__main__':unittest.main()
