import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from wi.runtime_host import build_runtime_host,RuntimeHostUnavailable,validate_runtime_catalog_grants
class RuntimeHostTests(unittest.TestCase):
 def test_runtime_does_not_start_without_explicit_principals(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/"config").mkdir()
   (root/"config"/"runtime_principals.json").write_text(json.dumps({"principals":[]}))
   with patch.dict(os.environ,{"WI_RUNTIME_SESSION_SECRET":"a"*64},clear=True):
    with self.assertRaises(RuntimeHostUnavailable):build_runtime_host(root=root,database=root/"wi.sqlite3")
 def test_invalid_runtime_secret_is_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/"config").mkdir()
   with patch.dict(os.environ,{"WI_RUNTIME_SESSION_SECRET":"short"},clear=True):
    with self.assertRaises(RuntimeHostUnavailable):build_runtime_host(root=root,database=root/"wi.sqlite3")
