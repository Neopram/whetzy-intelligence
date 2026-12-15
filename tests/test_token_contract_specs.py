from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerSessionAuthority
from wi.token_readiness import TokenReadinessRegistry
from wi.token_contract_specs import TokenContractSpecError, TokenContractSpecRegistry


class TokenContractSpecRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.database=Path(self.temp.name)/"wi.sqlite3"
        self.sessions=OwnerSessionAuthority(b"token-contract-spec-owner-secret-32bytes",
            self.database,owner_id="FGT",ttl_seconds=300)
        self.token=self.sessions.issue()
        self.proposals=TokenReadinessRegistry(self.database,owner_sessions=self.sessions,owner_id="FGT")
        p=self.proposals.create_proposal(owner_session=self.token,name="Contract spec test",
            symbol="CST",purpose="Research contract specification",
            token_necessity="Assess if tokenization is necessary.",
            alternatives=["NO_TOKEN","license"],issuer_hypothesis="Unknown",
            jurisdiction_hypotheses=["EU"],rights_summary="No rights granted")
        self.proposal_id=p["proposal_id"]
        self.service=TokenContractSpecRegistry(self.database,owner_sessions=self.sessions,owner_id="FGT")

    def tearDown(self):
        self.temp.cleanup()

    def payload(self):
        return {"proposal_id":self.proposal_id,"spec_version":1,
            "chain_family":"CHAIN_AGNOSTIC","token_standard":"UNDECIDED",
            "upgradeability_model":"No upgrade path selected; research only.",
            "privileged_roles":["DEFAULT_ADMIN_CANDIDATE","PAUSE_GUARDIAN_CANDIDATE"],
            "supply_cap_rule":"Hard cap requirement; implementation not selected.",
            "vesting_rule":"All allocations subject to separately reviewed vesting.",
            "emergency_controls":"Pause and recovery requirements are hypotheses only.",
            "recovery_model":"No signer or custody model selected.",
            "threats":["ADMIN_KEY_COMPROMISE","UPGRADE_ABUSE","REENTRANCY","ARITHMETIC_PRECISION","GOVERNANCE_CAPTURE"],
            "invariants":["MAX_SUPPLY_ENFORCED","NO_UNAUTHORIZED_MINT","VESTING_CANNOT_BE_BYPASSED","DECIMAL_PRECISION_BOUNDED","EVENTS_AUDITABLE"],
            "source_spec_sha256":"a"*64,"invariant_test_plan_sha256":"b"*64}

    def test_constructor_rejects_non_fgt_owner_identity(self):
        with self.assertRaises(ValueError):
            TokenContractSpecRegistry(self.database, owner_sessions=self.sessions, owner_id="owner")

    def test_spec_is_immutable_and_never_compiled_or_deployed(self):
        result=self.service.record_spec(owner_session=self.token,**self.payload())
        self.assertEqual("NOT_COMPILED",result["compilation"])
        self.assertEqual("DISABLED",result["deployment"])
        self.assertEqual("DISABLED",result["signing"])
        rows=self.service.list_specs(owner_session=self.token,proposal_id=self.proposal_id)
        self.assertEqual(result["spec_id"],rows[0]["spec_id"])
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE token_contract_specs SET chain_family='EVM_COMPATIBLE' WHERE spec_id=?",
                    (result["spec_id"],))

    def test_spec_versions_must_increase(self):
        self.service.record_spec(owner_session=self.token,**self.payload())
        with self.assertRaises(TokenContractSpecError):
            self.service.record_spec(owner_session=self.token,**self.payload())

    def test_unsupported_threat_or_invariant_is_rejected(self):
        payload=self.payload()
        payload["threats"][-1]="TOKEN_PRICE_MANIPULATION_GUARANTEED"
        with self.assertRaises(TokenContractSpecError):
            self.service.record_spec(owner_session=self.token,**payload)

    def test_short_hashes_are_rejected(self):
        payload=self.payload();payload["source_spec_sha256"]="not-a-hash"
        with self.assertRaises(TokenContractSpecError):
            self.service.record_spec(owner_session=self.token,**payload)

    def test_owner_revocation_is_checked_inside_spec_write_and_read(self):
        self.sessions.revoke(self.token)
        with self.assertRaises(PermissionError):
            self.service.record_spec(owner_session=self.token,**self.payload())
        with self.assertRaises(PermissionError):
            self.service.list_specs(owner_session=self.token)

    def test_unauthorized_owner_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.service.list_specs(owner_session="invalid")


if __name__=="__main__":
    unittest.main()
