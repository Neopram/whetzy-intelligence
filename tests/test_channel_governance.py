import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from wi.channel_governance import ChannelGovernanceService,ChannelGovernanceError,REQUIRED_EVIDENCE


class FakeOwner:
    def __init__(self,database):
        self.database=database
        self.connection_checks=0

    def verify(self,token,*,_connection=None):
        if token!="owner": raise PermissionError("bad session")
        if _connection is None or not _connection.in_transaction:
            raise PermissionError("session verification must share the caller transaction")
        self.connection_checks+=1
        return SimpleNamespace(owner_id="FGT",nonce="test-owner-session")


class ChannelGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
        with sqlite3.connect(self.db) as db:
            db.executescript("""
            CREATE TABLE commercial_offers(offer_id TEXT,offer_revision INTEGER);
            CREATE TABLE commercial_offer_events(offer_id TEXT,event_type TEXT);
            INSERT INTO commercial_offers VALUES('of-1',1);
            INSERT INTO commercial_offer_events VALUES('of-1','OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION');
            """)
        self.owner=FakeOwner(self.db)
        self.service=ChannelGovernanceService(self.db,owner_sessions=self.owner,owner_id="FGT")
        self.evidence={key:"evidence:"+key for key in REQUIRED_EVIDENCE}

    def tearDown(self): self.tmp.cleanup()

    def register(self):
        return self.service.register_channel(owner_session="owner",channel_type="OWN_STOREFRONT",
            provider_name="WI owned web store",legal_entity_ref="entity:1",
            jurisdiction="GR/EU",currency="EUR",evidence_refs=self.evidence)

    def test_channel_requires_all_governance_evidence(self):
        with self.assertRaises(ChannelGovernanceError):
            self.service.register_channel(owner_session="owner",channel_type="MARKETPLACE",
                provider_name="Market",legal_entity_ref="entity:1",jurisdiction="EU",
                currency="EUR",evidence_refs={"provider_terms":"only-one"})

    def test_channel_requires_owner_session(self):
        with self.assertRaises(PermissionError):
            self.service.register_channel(owner_session="bad",channel_type="OWN_STOREFRONT",
                provider_name="WI",legal_entity_ref="entity:1",jurisdiction="EU",
                currency="EUR",evidence_refs=self.evidence)

    def test_channel_approval_does_not_connect_or_publish(self):
        channel=self.register()
        result=self.service.approve_configuration(owner_session="owner",
            channel_id=channel["channel_id"],owner_decision_ref="owner:decision:1")
        self.assertEqual("CHANNEL_CONFIGURATION_APPROVED_NOT_CONNECTED",result["status"])

    def test_listing_requires_channel_approval(self):
        channel=self.register()
        with self.assertRaises(ChannelGovernanceError):
            self.service.prepare_listing(owner_session="owner",channel_id=channel["channel_id"],offer_id="of-1")

    def test_listing_draft_is_not_published(self):
        channel=self.register()
        self.service.approve_configuration(owner_session="owner",channel_id=channel["channel_id"],
            owner_decision_ref="owner:decision:1")
        listing=self.service.prepare_listing(owner_session="owner",
            channel_id=channel["channel_id"],offer_id="of-1")
        self.assertEqual("LISTING_READY_NOT_PUBLISHED",listing["status"])

    def test_channel_inventory_is_bounded_and_reports_disabled_connectivity(self):
        channel=self.register()
        rows=self.service.list_channels(owner_session="owner",limit=10)
        self.assertEqual(channel["channel_id"],rows[0]["channel_id"])
        self.assertEqual("DRAFT_NOT_CONNECTED",rows[0]["status"])
        self.assertEqual("DISABLED",rows[0]["external_connection"])
        self.assertNotIn("legal_entity_ref",rows[0])
        with self.assertRaises(ChannelGovernanceError):
            self.service.list_channels(owner_session="owner",limit=0)

    def test_owner_session_is_verified_inside_each_service_transaction(self):
        self.register()
        self.service.list_channels(owner_session="owner")
        self.assertGreaterEqual(self.owner.connection_checks,2)

    def test_owner_authority_must_share_the_canonical_database(self):
        other=str(Path(self.tmp.name)/"other.sqlite")
        with self.assertRaisesRegex(ValueError,"share one canonical SQLite database"):
            ChannelGovernanceService(self.db,owner_sessions=FakeOwner(other),owner_id="FGT")

    def test_channel_configuration_is_immutable(self):
        channel=self.register()
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM commercial_channels WHERE channel_id=?",(channel["channel_id"],))


if __name__=="__main__": unittest.main()
