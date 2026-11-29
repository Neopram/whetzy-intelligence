"""Tests for governed operations planning and venture stage gates."""
import json,sqlite3,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from wi.ledger import EventLedger
from wi.operations import OperationsStore

class OperationsTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.db"
  self.ledger=EventLedger(self.db)
  self.catalog=Path(self.tmp.name)/"departments.json"
  self.catalog.write_text(json.dumps({"departments":[{"id":"core"},{"id":"whetzy"},{"id":"research-ventures"}]}))
  self.ops=OperationsStore(self.db,self.ledger,owner_id="owner",department_catalog=self.catalog)
 def tearDown(self):self.tmp.cleanup()
 def test_department_inventory_is_catalog_derived(self):
  self.assertEqual(self.ops.department_inventory()["total"],3)
 def test_plan_requires_owner_and_valid_acyclic_dependencies(self):
  tasks=[{"id":"research","department":"research-ventures","title":"Research","objective":"Find problem","acceptance":"Evidence dossier"},
         {"id":"build","department":"core","title":"Prototype","objective":"Build","acceptance":"Tests","depends_on":["research"]}]
  with self.assertRaises(PermissionError):
   self.ops.create_plan(plan_id="p1",title="Plan",objective="Objective",tasks=tasks,actor_id="agent")
  plan=self.ops.create_plan(plan_id="p1",title="Plan",objective="Objective",tasks=tasks,actor_id="owner")
  self.assertEqual(plan["plan"]["tasks"][1]["status"],"BLOCKED")
  cyclic=[tasks[0]|{"depends_on":["build"]},tasks[1]]
  with self.assertRaises(ValueError):
   self.ops.create_plan(plan_id="p2",title="Cycle",objective="Objective",tasks=cyclic,actor_id="owner")
 def test_venture_pipeline_requires_evidence_for_each_owner_gate(self):
  opp=self.ops.record_opportunity(opportunity_id="saas-1",name="Tiny SaaS",problem="Manual work",buyer="SMB",
    department="research-ventures",evidence=[{"ref":"source:1","type":"interview"}],assumptions=["Willingness to pay"],actor_id="owner")
  self.assertEqual(opp["stage"],"DISCOVERY")
  with self.assertRaises(ValueError):
   self.ops.advance_opportunity(opportunity_id="saas-1",next_stage="MVP",actor_id="owner",decision_evidence=["proof"])
  advanced=self.ops.advance_opportunity(opportunity_id="saas-1",next_stage="PROBLEM_VALIDATION",actor_id="owner",decision_evidence=["interviews:report"])
  self.assertEqual(advanced["stage"],"PROBLEM_VALIDATION")
 def test_rejects_split_ledger_database(self):
  with self.assertRaisesRegex(ValueError,"share one database"):
   OperationsStore(Path(self.tmp.name)/"other.db",self.ledger,owner_id="owner",department_catalog=self.catalog)

 def test_plan_and_venture_writes_roll_back_when_audit_append_fails(self):
  tasks=[{"id":"research","department":"research-ventures","title":"Research","objective":"Find problem","acceptance":"Evidence dossier"}]
  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("ledger failure")):
   with self.assertRaises(RuntimeError):
    self.ops.create_plan(plan_id="rollback-plan",title="Plan",objective="Objective",tasks=tasks,actor_id="owner")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM operation_plans WHERE plan_id='rollback-plan'").fetchone()[0])

  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("ledger failure")):
   with self.assertRaises(RuntimeError):
    self.ops.record_opportunity(opportunity_id="rollback-venture",name="Idea",problem="Problem",buyer="SMB",
     department="research-ventures",evidence=[],assumptions=["Assumption"],actor_id="owner")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM venture_opportunities WHERE opportunity_id='rollback-venture'").fetchone()[0])

  self.ops.record_opportunity(opportunity_id="stage-rollback",name="Idea",problem="Problem",buyer="SMB",
   department="research-ventures",evidence=[{"ref":"source:1","type":"report"}],assumptions=["Assumption"],actor_id="owner")
  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("ledger failure")):
   with self.assertRaises(RuntimeError):
    self.ops.advance_opportunity(opportunity_id="stage-rollback",next_stage="PROBLEM_VALIDATION",
     actor_id="owner",decision_evidence=["review:1"])
  with sqlite3.connect(self.db) as db:
   self.assertEqual("DISCOVERY",db.execute("SELECT stage FROM venture_opportunities WHERE opportunity_id='stage-rollback'").fetchone()[0])

