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
        self.mentor=self.sessions.issue("mentor")
        self.vault=EncryptedArtifactVault(self.db,Path(self.tmp.name)/"vault",self.ledger,
            owner_id="FGT",encryption_provider=Cipher(),owner_sessions=self.owner,
            runtime_sessions=self.sessions)
        self.knowledge=KnowledgeRegistry(self.db,self.ledger);self.career=CareerService(self.ledger)
        self.merit=MeritEngine(self.ledger);self.succession=SuccessionRegistry(self.db,self.ledger,owner_id="FGT")
        self.academy=AcademyService(self.db,ledger=self.ledger,owner_sessions=self.owner,
            runtime_sessions=self.sessions,knowledge_registry=self.knowledge,career_service=self.career,
            merit_engine=self.merit,succession_registry=self.succession,artifact_vault=self.vault)

    def tearDown(self):self.tmp.cleanup()

    def evidence(self,prefix="ev",learner="learner",assessor="assessor",department="core",count=3,
                 delegated=False):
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
                actor_id=learner,department=department,
                allowed_agents=[learner] if delegated else list(dict.fromkeys([learner,assessor])),
                data_class="INTERNAL")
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


    def test_delegated_assessment_reads_require_live_assessor_and_owner_grants(self):
        self.academy.enroll(agent_token=self.learner,enrollment_id="delegated-enroll",
            curriculum_id="WI-FOUNDATIONS",version=1)
        assessment_id="delegated-assessment"
        refs=self.evidence(prefix=assessment_id,delegated=True)
        for ref in [item[8:] for item in refs if item.startswith("artifact:")]:
            self.vault.grant_review_access(owner_token=self.owner_token,
                artifact_ref=ref,learner_id="learner",assessor_id="assessor",
                department="core",review_case_id=assessment_id,
                reason_ref="owner-review:delegated-assessment")
        result=self.academy.record_assessment(assessor_token=self.assessor,
            assessment_id=assessment_id,enrollment_id="delegated-enroll",
            skill_id="evidence-synthesis",
            rubric_scores={d:.92 for d in ("accuracy","provenance","reasoning","policy","handoff")},
            evidence_refs=refs)
        self.assertEqual(result["state"],"PASSED")
        self.assertEqual(result["verified_evidence_count"],3)

    def test_owner_revocation_inside_certificate_issue_transaction_blocks_commit(self):
        self.enroll_and_assess()
        original=self.academy._owner
        revoked=False
        def revoke_after_initial_check(token,*,_connection=None):
            nonlocal revoked
            identity=original(token,_connection=_connection)
            if _connection is None and not revoked:
                revoked=True
                self.owner.revoke(token)
            return identity
        self.academy._owner=revoke_after_initial_check
        with self.assertRaises(AcademyDenied):
            self.academy.issue_certificate(owner_token=self.owner_token,
                certificate_record_id="cert-revoked-owner",assessment_id="assessment-1",
                approval_ref="fgt-approval:revocation-race")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM academy_certifications WHERE certificate_record_id=?",
                ("cert-revoked-owner",)).fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='academy.certification.issued' AND aggregate_id=?",
                ("cert-revoked-owner",)).fetchone()[0],0)

    def test_owner_revocation_inside_certificate_revoke_transaction_blocks_commit(self):
        self.enroll_and_assess()
        self.academy.issue_certificate(owner_token=self.owner_token,
            certificate_record_id="cert-revoke-race",assessment_id="assessment-1",
            approval_ref="fgt-approval:issue-before-revoke-race")
        original=self.academy._owner
        revoked=False
        def revoke_after_initial_check(token,*,_connection=None):
            nonlocal revoked
            identity=original(token,_connection=_connection)
            if _connection is None and not revoked:
                revoked=True
                self.owner.revoke(token)
            return identity
        self.academy._owner=revoke_after_initial_check
        with self.assertRaises(AcademyDenied):
            self.academy.revoke_certificate(owner_token=self.owner_token,
                certificate_record_id="cert-revoke-race",reason_ref="fgt-reason:revocation-race")
        with sqlite3.connect(self.db) as db:
            state=db.execute("SELECT state FROM academy_certification_events WHERE certificate_record_id=? ORDER BY event_id DESC LIMIT 1",
                ("cert-revoke-race",)).fetchone()[0]
            count=db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='academy.certification.revoked' AND aggregate_id=?",
                ("cert-revoke-race",)).fetchone()[0]
        self.assertEqual(state,"ISSUED")
        self.assertEqual(count,0)

    def test_owner_read_revocation_is_checked_inside_same_snapshot(self):
        original=self.academy._owner
        revoked=False
        def revoke_at_transaction_check(token,*,_connection=None):
            nonlocal revoked
            if _connection is not None and not revoked:
                revoked=True
                self.owner.revoke(token)
            return original(token,_connection=_connection)
        self.academy._owner=revoke_at_transaction_check
        with self.assertRaises(AcademyDenied):
            self.academy.summary(owner_token=self.owner_token)


    def test_revoked_mentor_certificate_cannot_be_used_after_preflight(self):
        self.academy.enroll(agent_token=self.mentor,enrollment_id="mentor-enroll-race",
            curriculum_id="WI-FOUNDATIONS",version=1)
        refs=self.evidence(prefix="mentor-cert-race",learner="mentor",assessor="assessor")
        self.academy.record_assessment(assessor_token=self.assessor,assessment_id="mentor-assessment-race",
            enrollment_id="mentor-enroll-race",skill_id="evidence-synthesis",
            rubric_scores={d:.92 for d in ("accuracy","provenance","reasoning","policy","handoff")},
            evidence_refs=refs)
        self.academy.issue_certificate(owner_token=self.owner_token,
            certificate_record_id="mentor-cert-race",assessment_id="mentor-assessment-race",
            approval_ref="fgt-approval:mentor-cert")
        original=self.academy._active_certifications
        revoked=False
        def revoke_after_certificate_lookup(agent_id):
            nonlocal revoked
            certificates=original(agent_id)
            if agent_id=="mentor" and not revoked:
                revoked=True
                self.academy.revoke_certificate(owner_token=self.owner_token,
                    certificate_record_id="mentor-cert-race",reason_ref="fgt-reason:mentor-cert-race")
            return certificates
        self.academy._active_certifications=revoke_after_certificate_lookup
        with self.assertRaises(AcademyDenied):
            self.academy.assign_mentor(owner_token=self.owner_token,
                assignment_id="mentor-assignment-race",learner_id="learner",mentor_id="mentor",
                skill_id="evidence-synthesis",department="core",compartment="PUBLIC",
                goal="Verify certificate revocation fence")
        with sqlite3.connect(self.db) as db:
            count=db.execute("SELECT COUNT(*) FROM mentorship_assignments WHERE assignment_id=?",
                ("mentor-assignment-race",)).fetchone()[0]
            ledger=db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='academy.mentor.assigned' AND aggregate_id=?",
                ("mentor-assignment-race",)).fetchone()[0]
        self.assertEqual(count,0)
        self.assertEqual(ledger,0)


    def test_assessor_session_revoked_before_assessment_commit_is_denied(self):
        self.academy.enroll(agent_token=self.learner,enrollment_id="assessor-revoke-enroll",
            curriculum_id="WI-FOUNDATIONS",version=1)
        refs=self.evidence(prefix="assessor-revoke")
        original=self.academy._agent
        revoked=False
        def revoke_after_preflight(token,*,_connection=None):
            nonlocal revoked
            identity=original(token,_connection=_connection)
            if _connection is None and not revoked:
                revoked=True
                self.sessions.revoke_session(token)
            return identity
        self.academy._agent=revoke_after_preflight
        with self.assertRaises(AcademyDenied):
            self.academy.record_assessment(assessor_token=self.assessor,
                assessment_id="assessor-revoke-assessment",enrollment_id="assessor-revoke-enroll",
                skill_id="evidence-synthesis",
                rubric_scores={d:.92 for d in ("accuracy","provenance","reasoning","policy","handoff")},
                evidence_refs=refs)
        with sqlite3.connect(self.db) as db:
            assessments=db.execute("SELECT COUNT(*) FROM academy_assessment_attempts WHERE assessment_id=?",
                ("assessor-revoke-assessment",)).fetchone()[0]
            events=db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='academy.assessment.recorded' AND aggregate_id=?",
                ("assessor-revoke-assessment",)).fetchone()[0]
        self.assertEqual(assessments,0)
        self.assertEqual(events,0)


    def test_assessor_revocation_blocks_merit_event_commit(self):
        refs=self.evidence(prefix="merit-revoke")
        original=self.academy._agent
        revoked=False
        def revoke_after_preflight(token,*,_connection=None):
            nonlocal revoked
            identity=original(token,_connection=_connection)
            if _connection is None and not revoked:
                revoked=True
                self.sessions.revoke_session(token)
            return identity
        self.academy._agent=revoke_after_preflight
        with self.assertRaises(AcademyDenied):
            self.academy.assess_merit(assessor_token=self.assessor,agent_id="learner",
                department="core",evidence_refs=refs,
                dimensions={"correctness":.9,"reproducibility":.9,"robustness":.9,
                    "error_detection":.9,"collaboration":.9,"efficiency":.9})
        with sqlite3.connect(self.db) as db:
            count=db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='merit.assessed' AND aggregate_id='learner'").fetchone()[0]
        self.assertEqual(count,0)


    def test_agent_revocation_is_checked_inside_progress_read_snapshot(self):
        original=self.academy._agent
        revoked=False
        def revoke_at_read_snapshot(token,*,_connection=None):
            nonlocal revoked
            if _connection is not None and not revoked:
                revoked=True
                self.sessions.revoke_session(token)
            return original(token,_connection=_connection)
        self.academy._agent=revoke_at_read_snapshot
        with self.assertRaises(AcademyDenied):
            self.academy.my_progress(agent_token=self.learner)


    def test_agent_revocation_before_enrollment_commit_is_denied(self):
        original=self.academy._agent
        revoked=False
        def revoke_after_preflight(token,*,_connection=None):
            nonlocal revoked
            identity=original(token,_connection=_connection)
            if _connection is None and not revoked:
                revoked=True
                self.sessions.revoke_session(token)
            return identity
        self.academy._agent=revoke_after_preflight
        with self.assertRaises(AcademyDenied):
            self.academy.enroll(agent_token=self.learner,enrollment_id="enroll-revoked-agent",
                curriculum_id="WI-FOUNDATIONS",version=1)
        with sqlite3.connect(self.db) as db:
            count=db.execute("SELECT COUNT(*) FROM academy_enrollments WHERE enrollment_id=?",
                ("enroll-revoked-agent",)).fetchone()[0]
            events=db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='academy.enrollment.created' AND aggregate_id=?",
                ("enroll-revoked-agent",)).fetchone()[0]
        self.assertEqual(count,0)
        self.assertEqual(events,0)

    def test_curriculum_manifest_cannot_rewrite_an_existing_version(self):
        manifest=json.loads(self.academy.curriculum_path.read_text(encoding="utf-8"))
        manifest["curricula"][0]["title"]="Tampered same-version curriculum"
        path=Path(self.tmp.name)/"tampered-curriculum.json"
        path.write_text(json.dumps(manifest),encoding="utf-8")
        with self.assertRaises(AcademyDenied):
            AcademyService(self.db,ledger=self.ledger,owner_sessions=self.owner,
                runtime_sessions=self.sessions,knowledge_registry=self.knowledge,
                career_service=self.career,merit_engine=self.merit,
                succession_registry=self.succession,artifact_vault=self.vault,
                curriculum_path=path)

    def test_malformed_assessment_definition_fails_with_validation_error(self):
        course=self.academy._course("WI-FOUNDATIONS",1)
        course["assessment"]=None
        with self.assertRaises(ValueError):
            self.academy._validate_course(course)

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
        with sqlite3.connect(self.db) as db:
            skill_projection=db.execute("SELECT COUNT(*) FROM skill_assessments WHERE assessment_id=?",
                ("assessment-1",)).fetchone()[0]
            linked_events=db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type IN ('academy.assessment.recorded','academy.skill_assessed')
                AND (aggregate_id=? OR correlation_id=?)""",
                ("assessment-1","assessment-1")).fetchone()[0]
        self.assertEqual(skill_projection,1)
        self.assertEqual(linked_events,2)
        cert=self.academy.issue_certificate(owner_token=self.owner_token,
            certificate_record_id="cert-1",assessment_id="assessment-1",approval_ref="fgt-approval:academy-1")
        self.assertEqual(cert["state"],"ISSUED")
        self.assertEqual(self.sessions.get_principal("learner").skills,("evidence-synthesis",))
        self.assertFalse(cert["permissions_changed"])
        with sqlite3.connect(self.db) as db:
            career=db.execute("""SELECT payload_json FROM ledger_events
                WHERE event_type='career.skill.verified' AND aggregate_id='learner'
                ORDER BY event_id DESC LIMIT 1""").fetchone()
            assessment=db.execute("""SELECT evidence_refs_json FROM academy_assessment_attempts
                WHERE assessment_id='assessment-1'""").fetchone()
        self.assertIsNotNone(career)
        self.assertIn(json.loads(career[0])["evidence_ref"],json.loads(assessment[0]))

    def test_certificate_and_career_skill_projection_rollback_as_one_transaction(self):
        self.enroll_and_assess()
        original=self.career.record_in_transaction
        def fail_career(db, **kwargs):
            raise RuntimeError("injected certificate career projection failure")
        self.career.record_in_transaction=fail_career
        with self.assertRaisesRegex(RuntimeError,"injected certificate career projection"):
            self.academy.issue_certificate(owner_token=self.owner_token,
                certificate_record_id="cert-atomic",assessment_id="assessment-1",
                approval_ref="fgt-approval:atomic")
        self.career.record_in_transaction=original
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM academy_certifications WHERE certificate_record_id='cert-atomic'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM academy_certification_events WHERE certificate_record_id='cert-atomic'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='academy.certification.issued' AND aggregate_id='cert-atomic'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='career.skill.verified' AND aggregate_id='learner'").fetchone()[0],0)

    def test_assessment_and_skill_projection_rollback_as_one_transaction(self):
        self.academy.enroll(agent_token=self.learner,enrollment_id="enroll-atomic",
            curriculum_id="WI-FOUNDATIONS",version=1)
        refs=self.evidence(prefix="atomic")
        original=self.knowledge.record_assessment_in_transaction
        def fail_after_projection(db, **kwargs):
            original(db, **kwargs)
            raise RuntimeError("injected failure after skill projection")
        self.knowledge.record_assessment_in_transaction=fail_after_projection
        with self.assertRaisesRegex(RuntimeError,"injected failure"):
            self.academy.record_assessment(assessor_token=self.assessor,assessment_id="assessment-atomic",
                enrollment_id="enroll-atomic",skill_id="evidence-synthesis",
                rubric_scores={d:.92 for d in ("accuracy","provenance","reasoning","policy","handoff")},
                evidence_refs=refs)
        with sqlite3.connect(self.db) as db:
            academy_rows=db.execute("SELECT COUNT(*) FROM academy_assessment_attempts WHERE assessment_id=?",
                ("assessment-atomic",)).fetchone()[0]
            skill_rows=db.execute("SELECT COUNT(*) FROM skill_assessments WHERE assessment_id=?",
                ("assessment-atomic",)).fetchone()[0]
            event_rows=db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type IN ('academy.assessment.recorded','academy.skill_assessed')
                AND (aggregate_id=? OR correlation_id=?)""",
                ("assessment-atomic","assessment-atomic")).fetchone()[0]
        self.assertEqual(academy_rows,0)
        self.assertEqual(skill_rows,0)
        self.assertEqual(event_rows,0)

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

    def test_rubric_requires_exact_dimensions_and_rejects_boolean_scores(self):
        self.academy.enroll(agent_token=self.learner,enrollment_id="enroll-rubric",
            curriculum_id="WI-FOUNDATIONS",version=1)
        refs=self.evidence(prefix="rubric")
        with self.assertRaises(ValueError):
            self.academy.record_assessment(assessor_token=self.assessor,assessment_id="rubric-missing",
                enrollment_id="enroll-rubric",skill_id="evidence-synthesis",
                rubric_scores={"accuracy":.9},evidence_refs=refs)
        with self.assertRaises(ValueError):
            self.academy.record_assessment(assessor_token=self.assessor,assessment_id="rubric-bool",
                enrollment_id="enroll-rubric",skill_id="evidence-synthesis",
                rubric_scores={d:(True if d=="accuracy" else .9) for d in ("accuracy","provenance","reasoning","policy","handoff")},
                evidence_refs=refs)

    def test_certified_mentor_assignment_is_owner_gated_and_public_only(self):
        self.academy.enroll(agent_token=self.mentor,enrollment_id="mentor-enroll",
            curriculum_id="WI-FOUNDATIONS",version=1)
        refs=self.evidence(prefix="mentor",learner="mentor",assessor="assessor")
        self.academy.record_assessment(assessor_token=self.assessor,assessment_id="mentor-assessment",
            enrollment_id="mentor-enroll",skill_id="evidence-synthesis",
            rubric_scores={d:.95 for d in ("accuracy","provenance","reasoning","policy","handoff")},
            evidence_refs=refs)
        self.academy.issue_certificate(owner_token=self.owner_token,certificate_record_id="mentor-cert",
            assessment_id="mentor-assessment",approval_ref="fgt-approval:mentor-cert")
        assignment=self.academy.assign_mentor(owner_token=self.owner_token,assignment_id="mentor-assignment",
            learner_id="learner",mentor_id="mentor",skill_id="evidence-synthesis",
            department="core",compartment="PUBLIC",goal="Improve evidence synthesis")
        self.assertEqual(assignment["status"],"ACTIVE")
        with sqlite3.connect(self.db) as db:
            projection=db.execute("SELECT COUNT(*) FROM mentorship_assignments WHERE assignment_id=?",
                ("mentor-assignment",)).fetchone()[0]
            academy_event=db.execute("SELECT COUNT(*) FROM academy_mentorship_events WHERE assignment_id=?",
                ("mentor-assignment",)).fetchone()[0]
            career_events=db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='career.mentorship.recorded' AND payload_json LIKE ?""",
                ("%mentor-assignment%",)).fetchone()[0]
        self.assertEqual(projection,1)
        self.assertEqual(academy_event,1)
        self.assertEqual(career_events,2)
        with self.assertRaises(AcademyDenied):
            self.academy.assign_mentor(owner_token=self.owner_token,assignment_id="restricted-mentor",
                learner_id="learner",mentor_id="mentor",skill_id="evidence-synthesis",
                department="core",compartment="RESTRICTED",goal="Restricted work")
        self.assertEqual(self.sessions.get_principal("learner").skills,("evidence-synthesis",))

    def test_mentorship_and_career_events_rollback_as_one_transaction(self):
        self.academy.enroll(agent_token=self.mentor,enrollment_id="mentor-atomic-enroll",
            curriculum_id="WI-FOUNDATIONS",version=1)
        refs=self.evidence(prefix="mentor-atomic",learner="mentor",assessor="assessor")
        self.academy.record_assessment(assessor_token=self.assessor,assessment_id="mentor-atomic-assessment",
            enrollment_id="mentor-atomic-enroll",skill_id="evidence-synthesis",
            rubric_scores={d:.95 for d in ("accuracy","provenance","reasoning","policy","handoff")},
            evidence_refs=refs)
        self.academy.issue_certificate(owner_token=self.owner_token,
            certificate_record_id="mentor-atomic-cert",assessment_id="mentor-atomic-assessment",
            approval_ref="fgt-approval:mentor-atomic")
        original=self.career.record_in_transaction
        def fail_after_career_event(db, **kwargs):
            original(db, **kwargs)
            raise RuntimeError("injected career event failure")
        self.career.record_in_transaction=fail_after_career_event
        with self.assertRaisesRegex(RuntimeError,"injected career event"):
            self.academy.assign_mentor(owner_token=self.owner_token,assignment_id="mentor-assignment-atomic",
                learner_id="learner",mentor_id="mentor",skill_id="evidence-synthesis",
                department="core",compartment="PUBLIC",goal="Atomic mentorship")
        self.career.record_in_transaction=original
        with sqlite3.connect(self.db) as db:
            registry_rows=db.execute("SELECT COUNT(*) FROM mentorship_assignments WHERE assignment_id=?",
                ("mentor-assignment-atomic",)).fetchone()[0]
            academy_rows=db.execute("SELECT COUNT(*) FROM academy_mentorship_events WHERE assignment_id=?",
                ("mentor-assignment-atomic",)).fetchone()[0]
            audit_rows=db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type IN ('mentorship.assigned','academy.mentor.assigned',
                    'career.mentorship.recorded') AND
                    (aggregate_id=? OR payload_json LIKE ?)""",
                ("mentor-assignment-atomic","%mentor-assignment-atomic%")).fetchone()[0]
        self.assertEqual(registry_rows,0)
        self.assertEqual(academy_rows,0)
        self.assertEqual(audit_rows,0)


    def test_promotion_review_rejects_owner_revoked_after_initial_check(self):
        proposal_refs=self.evidence(prefix="promotion-revoke",learner="learner",assessor="learner")
        self.academy.propose_promotion(agent_token=self.learner,proposal_id="promotion-revoke",
            department="core",proposed_state="SPECIALIST",rationale="Revocation race test",
            evidence_refs=proposal_refs)
        original=self.academy._owner
        revoked=False
        def revoke_after_initial_check(token,*,_connection=None):
            nonlocal revoked
            identity=original(token,_connection=_connection)
            if _connection is None and not revoked:
                revoked=True
                self.owner.revoke(token)
            return identity
        self.academy._owner=revoke_after_initial_check
        with self.assertRaises(AcademyDenied):
            self.academy.review_promotion(owner_token=self.owner_token,
                proposal_id="promotion-revoke",decision="APPROVE",reason_ref="fgt-review:revoke-race")
        with sqlite3.connect(self.db) as db:
            latest=db.execute("SELECT state FROM academy_promotion_events WHERE proposal_id=? ORDER BY event_id DESC LIMIT 1",
                ("promotion-revoke",)).fetchone()[0]
            reviewed=db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='academy.promotion.reviewed' AND aggregate_id=?",
                ("promotion-revoke",)).fetchone()[0]
        self.assertEqual(latest,"PENDING_OWNER_REVIEW")
        self.assertEqual(reviewed,0)

    def test_promotion_and_succession_are_descriptive_not_permission_changes(self):
        proposal_refs=self.evidence(prefix="promotion",learner="learner",assessor="learner")
        proposal=self.academy.propose_promotion(agent_token=self.learner,proposal_id="promotion-1",
            department="core",proposed_state="SPECIALIST",rationale="Evidence-backed progression",
            evidence_refs=proposal_refs)
        self.assertEqual(proposal["state"],"PENDING_OWNER_REVIEW")
        reviewed=self.academy.review_promotion(owner_token=self.owner_token,proposal_id="promotion-1",
            decision="APPROVE",reason_ref="fgt-review:promotion-1")
        self.assertEqual(reviewed["state"],"APPROVED_DESCRIPTIVE_STATE")
        self.academy.create_succession_role(owner_token=self.owner_token,role_id="core-lead",
            title="Core Lead",department="core",incumbent_agent_id="learner",criticality="HIGH")
        self.academy.add_succession_candidate(owner_token=self.owner_token,role_id="core-lead",
            candidate_agent_id="mentor")
        readiness_refs=self.evidence(prefix="succession",learner="mentor",assessor="assessor")
        assessment=self.academy.assess_succession(assessor_token=self.assessor,role_id="core-lead",
            candidate_agent_id="mentor",evidence_refs=readiness_refs,result="PASS")
        self.assertEqual(assessment["candidates"][0]["status"],"READY")
        appointed=self.academy.appoint_successor(owner_token=self.owner_token,role_id="core-lead",
            candidate_agent_id="mentor",approval_ref="fgt-approval:succession-1")
        self.assertEqual(appointed["incumbent_agent_id"],"mentor")
        self.assertEqual(self.sessions.get_principal("mentor").skills,("mentoring","evidence-synthesis"))

    def test_succession_projections_and_ledger_rollback_as_one_transaction(self):
        original_event=self.academy._succession_event
        def fail_academy_projection(*args,**kwargs):
            raise RuntimeError("injected Academy succession projection failure")

        self.academy._succession_event=fail_academy_projection
        with self.assertRaisesRegex(RuntimeError,"injected Academy succession"):
            self.academy.create_succession_role(owner_token=self.owner_token,role_id="atomic-role",
                title="Atomic Lead",department="core",incumbent_agent_id="learner",criticality="HIGH")
        self.academy._succession_event=original_event
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM succession_roles WHERE role_id='atomic-role'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='succession.role.registered' AND aggregate_id='atomic-role'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM academy_succession_events WHERE role_id='atomic-role'").fetchone()[0],0)

        self.academy.create_succession_role(owner_token=self.owner_token,role_id="atomic-role",
            title="Atomic Lead",department="core",incumbent_agent_id="learner",criticality="HIGH")
        self.academy._succession_event=fail_academy_projection
        with self.assertRaisesRegex(RuntimeError,"injected Academy succession"):
            self.academy.add_succession_candidate(owner_token=self.owner_token,role_id="atomic-role",
                candidate_agent_id="mentor")
        self.academy._succession_event=original_event
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM succession_candidates WHERE role_id='atomic-role'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='succession.candidate.added' AND aggregate_id='atomic-role'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM academy_succession_events WHERE role_id='atomic-role' AND event_type='CANDIDATE_ADDED'").fetchone()[0],0)

        self.academy.add_succession_candidate(owner_token=self.owner_token,role_id="atomic-role",
            candidate_agent_id="mentor")
        refs=self.evidence(prefix="succession-atomic",learner="mentor",assessor="assessor")
        self.academy._succession_event=fail_academy_projection
        with self.assertRaisesRegex(RuntimeError,"injected Academy succession"):
            self.academy.assess_succession(assessor_token=self.assessor,role_id="atomic-role",
                candidate_agent_id="mentor",evidence_refs=refs,result="PASS")
        self.academy._succession_event=original_event
        with sqlite3.connect(self.db) as db:
            status=db.execute("SELECT status FROM succession_candidates WHERE role_id='atomic-role' AND candidate_agent_id='mentor'").fetchone()[0]
            self.assertEqual(status,"CANDIDATE")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='succession.readiness.assessed' AND aggregate_id='atomic-role'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM academy_succession_events WHERE role_id='atomic-role' AND event_type='READINESS_ASSESSED'").fetchone()[0],0)

        self.academy.assess_succession(assessor_token=self.assessor,role_id="atomic-role",
            candidate_agent_id="mentor",evidence_refs=refs,result="PASS")
        self.academy._succession_event=fail_academy_projection
        with self.assertRaisesRegex(RuntimeError,"injected Academy succession"):
            self.academy.appoint_successor(owner_token=self.owner_token,role_id="atomic-role",
                candidate_agent_id="mentor",approval_ref="fgt-approval:atomic-succession")
        self.academy._succession_event=original_event
        with sqlite3.connect(self.db) as db:
            incumbent=db.execute("SELECT incumbent_agent_id FROM succession_roles WHERE role_id='atomic-role'").fetchone()[0]
            self.assertEqual(incumbent,"learner")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='succession.owner_ratified' AND aggregate_id='atomic-role'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM academy_succession_events WHERE role_id='atomic-role' AND event_type='SUCCESSOR_RATIFIED'").fetchone()[0],0)

    def test_promotion_review_and_career_projection_rollback_together(self):
        refs=self.evidence(prefix="promotion-atomic",learner="learner",assessor="learner")
        self.academy.propose_promotion(agent_token=self.learner,proposal_id="promotion-atomic",
            department="core",proposed_state="SPECIALIST",rationale="Atomic career transition",
            evidence_refs=refs)
        original=self.career.record_in_transaction
        def fail_after_career_event(db,**kwargs):
            original(db,**kwargs)
            raise RuntimeError("injected career projection failure")
        self.career.record_in_transaction=fail_after_career_event
        with self.assertRaisesRegex(RuntimeError,"injected career projection"):
            self.academy.review_promotion(owner_token=self.owner_token,proposal_id="promotion-atomic",
                decision="APPROVE",reason_ref="fgt-review:promotion-atomic")
        self.career.record_in_transaction=original
        with sqlite3.connect(self.db) as db:
            state=db.execute("SELECT state FROM academy_promotion_events WHERE proposal_id=? ORDER BY event_id DESC LIMIT 1",
                ("promotion-atomic",)).fetchone()[0]
            self.assertEqual(state,"PENDING_OWNER_REVIEW")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='academy.promotion.reviewed' AND aggregate_id='promotion-atomic'").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='career.state.changed' AND payload_json LIKE ?",
                ("%promotion-atomic%",)).fetchone()[0],0)

    def test_certificate_revocation_and_stale_skill_projection_rollback_together(self):
        self.enroll_and_assess()
        self.academy.issue_certificate(owner_token=self.owner_token,
            certificate_record_id="cert-revoke-atomic",assessment_id="assessment-1",
            approval_ref="fgt-approval:issue")
        original=self.career.record_in_transaction
        def fail_career(db, **kwargs):
            raise RuntimeError("injected revocation career projection failure")
        self.career.record_in_transaction=fail_career
        with self.assertRaisesRegex(RuntimeError,"injected revocation career projection"):
            self.academy.revoke_certificate(owner_token=self.owner_token,
                certificate_record_id="cert-revoke-atomic",reason_ref="fgt-revocation:atomic")
        self.career.record_in_transaction=original
        with sqlite3.connect(self.db) as db:
            state=db.execute("""SELECT state FROM academy_certification_events
                WHERE certificate_record_id='cert-revoke-atomic' ORDER BY event_id DESC LIMIT 1""").fetchone()[0]
            stale=db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='career.skill.staled' AND aggregate_id='learner'""").fetchone()[0]
        self.assertEqual(state,"ISSUED")
        self.assertEqual(stale,0)

    def test_certificate_revocation_does_not_change_agent_principal(self):
        self.enroll_and_assess()
        self.academy.issue_certificate(owner_token=self.owner_token,certificate_record_id="cert-revoke",
            assessment_id="assessment-1",approval_ref="fgt-approval:issue")
        result=self.academy.revoke_certificate(owner_token=self.owner_token,
            certificate_record_id="cert-revoke",reason_ref="fgt-revocation:case-1")
        self.assertEqual(result["state"],"REVOKED")
        self.assertEqual(self.sessions.get_principal("learner").skills,("evidence-synthesis",))
        with sqlite3.connect(self.db) as db:
            stale=db.execute("""SELECT COUNT(*) FROM ledger_events
                WHERE event_type='career.skill.staled' AND aggregate_id='learner'""").fetchone()[0]
        self.assertEqual(stale,1)

if __name__=="__main__":unittest.main()
