import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from wi.runtime_host import build_runtime_host,RuntimeHostUnavailable,validate_runtime_catalog_grants,whetzy_owner_authority_ready,validate_runtime_owner_identity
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

 def test_whetzy_gateway_requires_canonical_fgt_owner_authority(self):
  self.assertFalse(whetzy_owner_authority_ready(None))
  self.assertFalse(whetzy_owner_authority_ready(SimpleNamespace(owner_id="owner")))
  self.assertFalse(whetzy_owner_authority_ready(SimpleNamespace(owner_id="other")))
  self.assertTrue(whetzy_owner_authority_ready(SimpleNamespace(owner_id="FGT")))

 def test_runtime_administration_requires_one_canonical_fgt_identity(self):
  self.assertEqual(validate_runtime_owner_identity(
   owner_sessions=SimpleNamespace(owner_id="FGT"),configured_owner_id="FGT"),"FGT")
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_owner_identity(owner_sessions=SimpleNamespace(owner_id="owner"),configured_owner_id="FGT")
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_owner_identity(owner_sessions=None,configured_owner_id="owner")

 def test_runtime_grants_must_exist_in_known_catalogs(self):
  departments,skills=validate_runtime_catalog_grants(
   departments=["core"],skills=["python"],
   known_departments={"core","whetzy"},known_skills={"python","testing"})
  self.assertEqual(departments,("core",))
  self.assertEqual(skills,("python",))
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_catalog_grants(departments=["unknown"],skills=["python"],
    known_departments={"core"},known_skills={"python"})
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_catalog_grants(departments=["core"],skills=["unknown"],
    known_departments={"core"},known_skills={"python"})
  with self.assertRaises(RuntimeHostUnavailable):
   validate_runtime_catalog_grants(departments=["core","core"],skills=["python"],
    known_departments={"core"},known_skills={"python"})
