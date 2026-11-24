import hashlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.whetzy_gateway import WhetzyGovernanceGateway
from wi.whetzy_github_reader import WhetzyGitHubReadAdapter, WhetzySourceReadDenied


COMMIT = "ea3e11b59f472bb0e8842dd56ab1f740af5a4855"


def blob_sha(content):
    data=content.encode("utf-8")
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()


class FakeGitHubClient:
    def __init__(self, content="print('safe')\n"):
        self.content=content
        self.calls=[]

    def fetch_file(self, *, repository, path, ref):
        self.calls.append((repository,path,ref))
        return {"path":path,"content":self.content,"sha":blob_sha(self.content)}


class WhetzyGitHubReadAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"wi.sqlite3"
        self.owner=OwnerSessionAuthority(b"owner-whetzy-test-secret-at-least-32-bytes",self.db,owner_id="FGT")
        self.owner_token=self.owner.issue()
        self.runtime=SessionAuthority(b"runtime-whetzy-test-secret-at-least-32-bytes",[
            AgentPrincipal("agent-a","v1",("product-engineering",),("python",))],database=self.db)
        self.runtime_token=self.runtime.issue("agent-a")
        self.ledger=EventLedger(self.db)
        self.gateway=WhetzyGovernanceGateway(self.db,owner_sessions=self.owner,
            runtime_sessions=self.runtime,ledger=self.ledger,owner_id="FGT")
        self.client=FakeGitHubClient()
        self.adapter=WhetzyGitHubReadAdapter(gateway=self.gateway,client=self.client)
        self.gateway.create_read_grant(owner_token=self.owner_token,grant_id="grant-1",agent_id="agent-a",
            resource="github.repository.source",target_repository="Neopram/whetzy",target_ref=COMMIT,
            environment="github_read_only",purpose="Whetzy source audit",data_class="internal",
            expires_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
            max_calls=10,reason_ref="owner:approval-1")

    def tearDown(self):
        self.temp.cleanup()

    def _read(self, **overrides):
        args=dict(runtime_token=self.runtime_token,grant_id="grant-1",request_id="request-1",
            path="backend/app.py",commit_sha=COMMIT,purpose="Whetzy source audit")
        args.update(overrides)
        return self.adapter.read_source_file(**args)

    def test_valid_file_returns_verified_content(self):
        result=self._read()
        self.assertEqual("print('safe')\n",result["content"])
        self.assertEqual("passed",result["safety_status"])
        self.assertEqual([("Neopram/whetzy","backend/app.py",COMMIT)],self.client.calls)

    def test_path_traversal_and_sensitive_paths_are_denied_before_fetch(self):
        for path in ("../.env","backend/.env.production","secrets/token.json","backend/credentials.json","backend/key.pem","backend/app.bin"):
            with self.assertRaises(WhetzySourceReadDenied):
                self._read(path=path,request_id="req-"+str(len(self.client.calls))+str(len(path)))
        self.assertEqual([],self.client.calls)

    def test_mutable_branch_ref_is_denied(self):
        with self.assertRaises(WhetzySourceReadDenied):
            self._read(commit_sha="master")
        self.assertEqual([],self.client.calls)

    def test_secret_content_is_quarantined(self):
        self.client.content='API_KEY = "super-secret-value-12345"\n'
        with self.assertRaises(WhetzySourceReadDenied):
            self._read()
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_personal_data_content_is_quarantined(self):
        self.client.content="Contact: person@example.com\n"
        with self.assertRaises(WhetzySourceReadDenied):
            self._read()
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_blob_integrity_mismatch_is_denied(self):
        self.client.fetch_file=lambda **kwargs: {"path":kwargs["path"],"content":"altered","sha":"0"*40}
        with self.assertRaises(WhetzySourceReadDenied):
            self._read()
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_oversized_file_is_denied(self):
        self.client.content="x"*(WhetzyGitHubReadAdapter.MAX_BYTES+1)
        with self.assertRaises(WhetzySourceReadDenied):
            self._read()
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_no_client_is_created_or_credentials_are_assumed(self):
        with self.assertRaises(ValueError):
            WhetzyGitHubReadAdapter(gateway=self.gateway,client=None)


if __name__=="__main__":
    unittest.main()
