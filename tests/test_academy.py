import hashlib,json,sqlite3,tempfile,unittest
from pathlib import Path
from wi.academy import AcademyDenied,AcademyEvidenceDenied,AcademyService
from wi.artifact_vault import EncryptedArtifactVault
from wi.career import CareerService
from wi.ledger import EventLedger
from wi.merit import MeritEngine
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal,SessionAuthority
from wi.succession import SuccessionRegistry
from wi.training import KnowledgeRegistry

class Cipher:
    def encrypt(self,v):return bytes(x^0x35 for x in v)
    def decrypt(self,v):return bytes(x^0x35 for x in v)

class AcademyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.db"
        self.ledger=EventLedger(self.db)
        self.owner=OwnerSessionAuthority(b"o"*32,self.db,owner_id="FGT");self.owner_token=self.owner.issue()
        principals=[
            AgentPrincipal("learner","runtime-learner",("core","research"),("evidence-synthesis",)),
            AgentPrincipal("assessor","runtime-assessor",("core","research"),("academy-assessor","review")),
            AgentPrincipal("mentor","runtime-mentor",("core",),("mentoring","evidence-synthesis")),
        ]
        self.sessions=SessionAuthority(b"r"*32,principals,database=self.db)
        self.learner=self.sessions.issue("learner");self.assessor=self.sessions.issue("assessor")
        self.vault=EncryptedArtifactVault(self.db,Path(self.tmp.name)/"vault",self.ledger,
            owner_id="FGT",encryption_provider=Cipher())
        self.knowledge=KnowledgeRegistry(self.db,self.ledger);self.career=CareerService(self.ledger)
        self.merit=MeritEngine(self.ledger);self.succession=SuccessionRegistry(self.db,self.ledger,owner_id="FGT")
        self.academy=AcademyService(self.db,ledger=self.ledger,owner_sessions=self.owner,
            runtime_sessions=self.sessions,knowledge_registry=self.knowledge,career_service=self.career,
            merit_engine=self.merit,succession_registry=self.succession,artifact_vault=self.vault)

    def tearDown(self):self.tmp.cleanup()

    def evidence(self,prefix="ev",learner="learner",assessor="assessor",department="core",count=3):
        with sqlite3.connect(self.db) as db:
            db.execute("CREATE TABLE IF NOT EXISTS missions(mission_id TEXT PRIMARY KEY,department TEXT NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS task_queue(task_id TEXT PRIMARY KEY,mission_id TEXT NOT NULL,
                department TEXT NOT NULL,assigned_agent_id TEXT NOT NULL,status TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_runs(run_id TEXT PRIMARY KEY,task_id TEXT NOT NULL,
                agent_id TEXT NOT NULL,status TEXT NOT NULL,artifact_ref TEXT NOT NULL,artifact_hash TEXT NOT NULL)""")
        refs=[]
        for i in range(count):
            mission=f"{prefix}-m-{i}";task=f"{prefix}-t-{i}";run=f"{prefix}-r-{i}"
            artifact=self.vault.put({"agent_id":learner,"task_id":task,"result":f"{prefix}-{i}"},
                actor_id=learner,department=department,allowed_agents=[learner,assessor],data_class="INTERNAL")
            with sqlite3.connect(self.db) as db:
                db.execute("INSERT INTO missions VALUES(?,?)",(mission,department))
                db.execute("INSERT INTO task_queue VALUES(?,?,?,?,?)",(task,mission,department,learner,"COMPLETED"))
                db.execute("INSERT INTO runtime_runs VALUES(?,?,?,?,?,?)",
                    (run,task,learner,"COMPLETED",artifact["artifact_ref"],artifact["artifact_hash"]))
            event=self.ledger.append(actor_id=learner,actor_version="runtime-learner",domain=department,
                event_type="runtime.result.persisted",aggregate_id=task,correlation_id=mission,
                payload={"run_id":run,"artifact_hash":artifact["artifact_hash"]})
            refs.extend([f"event:{event.event_id}",f"artifact:{artifact['artifact_ref']}"])
        return refs

    def enroll_and_assess(self,assessment_id="assessment-1",enrollment_id="enroll-1",score=.92):
        self.academy.enroll(agent_token=self.learner,enrollment_id=enrollment_id,
            curriculum_id="WI-FOUNDATIONS",version=1)
        refs=self.evidence(prefix=assessment_id)
        return self.academy.record_assessment(assessor_token=self.assessor,
            assessment_id=assessment_id,enrollment_id=enrollment_id,
            skill_id="evidence-synthesis",rubric_scores={d:score for d in ("accuracy","provenance","reasoning","policy","handoff")},
            evidence_refs=refs)

    def test_curriculum_enrollment_and_prerequisite_gate(self):
        courses=self.academy.list_curricula(agent_token=self.learner)
        self.assertIn("WI-FOUNDATIONS",{x["curriculum_id"] for x in courses})
        result=self.academy.enroll(agent_token=self.learner,enrollment_id="enroll-foundation",
            curriculum_id="WI-FOUNDATIONS",version=1)
        self.assertEqual(result["state"],"ENROLLED")
        with self.assertRaises(AcademyDenied):
            self.academy.enroll(agent_token=self.learner,enrollment_id="enroll-research",
                curriculum_id="WI-RESEARCH-ANALYST",version=1)

    def test_independent_assessment_and_owner_issued_certificate_do_not_grant_skills(self):
        result=self.enroll_and_assess()
        self.assertEqual(result["state"],"PASSED")
        cert=self.academy.issue_certificate(owner_token=self.owner_token,
            certificate_record_id="cert-1",assessment_id="assessment-1",approval_ref="fgt-approval:academy-1")
        self.assertEqual(cert["state"],"ISSUED")
        self.assertEqual(self.sessions.get_principal("learner").skills,("evidence-synthesis",))
        self.assertFalse(cert["permissions_changed"])

    def test_self_assessment_and_forged_evidence_are_denied(self):
        self.academy.enroll(agent_token=self.learner,enrollment_id="enroll-self",
            curriculum_id="WI-FOUNDATIONS",version=1)
        refs=self.evidence(prefix="self")
        with self.assertRaises(AcademyDenied):
            self.academy.record_assessment(assessor_token=self.learner,assessment_id="self-assess",
                enrollment_id="enroll-self",skill_id="evidence-synthesis",rubric_scores={d:.99 for d in ("accuracy","provenance","reasoning","policy","handoff")},
                evidence_refs=refs)
        with self.assertRaises(AcademyEvidenceDenied):
            self.academy.record_assessment(assessor_token=self.assessor,assessment_id="forged",
                enrollment_id="enroll-self",skill_id="evidence-synthesis",rubric_scores={d:.99 for d in ("accuracy","provenance","reasoning","policy","handoff")},
                evidence_refs=["event:999","artifact:sha256:fake"])

    def test_certificate_revocation_does_not_change_agent_principal(self):
        self.enroll_and_assess()
        self.academy.issue_certificate(owner_token=self.owner_token,certificate_record_id="cert-revoke",
            assessment_id="assessment-1",approval_ref="fgt-approval:issue")
        result=self.academy.revoke_certificate(owner_token=self.owner_token,
            certificate_record_id="cert-revoke",reason_ref="fgt-revocation:case-1")
        self.assertEqual(result["state"],"REVOKED")
        self.assertEqual(self.sessions.get_principal("learner").skills,("evidence-synthesis",))

if __name__=="__main__":unittest.main()
