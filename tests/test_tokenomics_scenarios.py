from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerSessionAuthority
from wi.token_readiness import TokenReadinessRegistry
from wi.tokenomics_scenarios import TokenomicsScenarioEngine, TokenomicsScenarioError


class TokenomicsScenarioEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.database=Path(self.temp.name)/"wi.sqlite3"
        self.sessions=OwnerSessionAuthority(b"tokenomics-owner-session-secret-32bytes",
            self.database,owner_id="FGT",ttl_seconds=300)
        self.token=self.sessions.issue()
        self.registry=TokenReadinessRegistry(self.database,owner_sessions=self.sessions,owner_id="FGT")
        proposal=self.registry.create_proposal(owner_session=self.token,name="Scenario test",
            symbol="SCN",purpose="Test tokenomics scenarios",token_necessity="Test if token is necessary",
            alternatives=["NO_TOKEN","subscription"],issuer_hypothesis="Unknown",
            jurisdiction_hypotheses=["EU"],rights_summary="No rights granted")
        self.proposal_id=proposal["proposal_id"]
        self.engine=TokenomicsScenarioEngine(self.database,owner_sessions=self.sessions,owner_id="FGT")

    def tearDown(self):
        self.temp.cleanup()

    def payload(self):
        cats={"FOUNDER_HYPOTHESIS":"40","AGENT_RESERVE_HYPOTHESIS":"20",
            "WI_TREASURY_HYPOTHESIS":"20","UNALLOCATED":"20"}
        vest={k:{"cliff_months":0,"vesting_months":12,"tge_unlock_percent":"0"} for k in cats}
        return {"proposal_id":self.proposal_id,"scenario_name":"Illustrative only",
            "max_supply":"1000000","decimals":2,
            "allocation_percentages":cats,"vesting_schedule":vest}

    def test_constructor_rejects_non_fgt_owner_identity(self):
        with self.assertRaises(ValueError):
            TokenomicsScenarioEngine(self.database, owner_sessions=self.sessions, owner_id="owner")

    def test_decimal_scenario_is_immutable_and_not_an_entitlement(self):
        result=self.engine.create_scenario(owner_session=self.token,**self.payload())
        self.assertEqual("SIMULATION_ONLY_NOT_AWARD",result["status"])
        self.assertFalse(result["outputs"]["financial_entitlements_created"])
        self.assertEqual("DISABLED",result["issuance"])
        self.assertEqual("NOT_COMPUTED",result["outputs"]["valuation"])
        self.assertEqual("400000.00",result["outputs"]["token_allocations"]["FOUNDER_HYPOTHESIS"])
        self.assertEqual("0.00",result["outputs"]["unlock_schedule"][0]["total_unlocked"])
        self.assertEqual("1000000.00",result["outputs"]["unlock_schedule"][3]["total_unlocked"])
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE tokenomics_scenarios SET scenario_name='changed' WHERE scenario_id=?",
                    (result["scenario_id"],))

    def test_float_and_nonfinite_inputs_are_rejected(self):
        payload=self.payload()
        payload["max_supply"]=float("nan")
        with self.assertRaises(TokenomicsScenarioError):
            self.engine.create_scenario(owner_session=self.token,**payload)
        payload=self.payload()
        payload["allocation_percentages"]["FOUNDER_HYPOTHESIS"]="NaN"
        with self.assertRaises(TokenomicsScenarioError):
            self.engine.create_scenario(owner_session=self.token,**payload)

    def test_allocations_must_sum_to_one_hundred_and_include_unallocated(self):
        payload=self.payload()
        payload["allocation_percentages"]["UNALLOCATED"]="19"
        with self.assertRaises(TokenomicsScenarioError):
            self.engine.create_scenario(owner_session=self.token,**payload)
        payload=self.payload()
        payload["allocation_percentages"].pop("UNALLOCATED")
        payload["vesting_schedule"].pop("UNALLOCATED")
        with self.assertRaises(TokenomicsScenarioError):
            self.engine.create_scenario(owner_session=self.token,**payload)

    def test_vesting_schedule_must_match_exact_allocation_categories(self):
        payload=self.payload()
        payload["vesting_schedule"]["EXTRA"]={"cliff_months":0,"vesting_months":0,"tge_unlock_percent":"100"}
        with self.assertRaises(TokenomicsScenarioError):
            self.engine.create_scenario(owner_session=self.token,**payload)

    def test_unauthorized_session_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.engine.list_scenarios(owner_session="invalid")

    def test_owner_revocation_is_checked_inside_scenario_write_and_read(self):
        self.sessions.revoke(self.token)
        with self.assertRaises(PermissionError):
            self.engine.create_scenario(owner_session=self.token,**self.payload())
        with self.assertRaises(PermissionError):
            self.engine.list_scenarios(owner_session=self.token)

    def test_scenarios_are_bounded_and_listed(self):
        created=self.engine.create_scenario(owner_session=self.token,**self.payload())
        rows=self.engine.list_scenarios(owner_session=self.token,proposal_id=self.proposal_id)
        self.assertEqual(created["scenario_id"],rows[0]["scenario_id"])
        with self.assertRaises(TokenomicsScenarioError):
            self.engine.list_scenarios(owner_session=self.token,limit=0)


if __name__=="__main__":
    unittest.main()
