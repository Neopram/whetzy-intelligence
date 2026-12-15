"""Evidence-backed Agent Academy; credentials never grant runtime permissions."""
from __future__ import annotations
import hashlib,json,re,sqlite3
from contextlib import closing
from datetime import datetime,timedelta,timezone
from pathlib import Path
from typing import Any
from .career import STATES as CAREER_STATES
from .ledger import EventLedger,canonical_json,utc_now


class AcademyDenied(PermissionError): pass
class AcademyEvidenceDenied(AcademyDenied): pass


class AcademyService:
    ASSESSOR_SKILLS={"academy-assessor","review","audit"}
    def __init__(self,database:str|Path,*,ledger:EventLedger,owner_sessions:Any,
                 runtime_sessions:Any,knowledge_registry:Any,career_service:Any,
                 merit_engine:Any,succession_registry:Any,artifact_vault:Any,
                 curriculum_path:str|Path|None=None,mentorship_policy_path:str|Path|None=None):
        self.database=str(database);self.ledger=ledger;self.owner_sessions=owner_sessions
        self.runtime_sessions=runtime_sessions;self.knowledge_registry=knowledge_registry
        self.career_service=career_service;self.merit_engine=merit_engine
        self.succession_registry=succession_registry;self.artifact_vault=artifact_vault
        if Path(ledger.database).resolve()!=Path(self.database).resolve():
            raise ValueError("Academy and EventLedger must share one database")
        if Path(knowledge_registry.database).resolve()!=Path(self.database).resolve():
            raise ValueError("Academy and KnowledgeRegistry must share one database")
        if Path(career_service.ledger.database).resolve()!=Path(self.database).resolve():
            raise ValueError("Academy and CareerService must share one database")
        if Path(merit_engine.ledger.database).resolve()!=Path(self.database).resolve():
            raise ValueError("Academy and MeritEngine must share one database")
        if Path(succession_registry.database).resolve()!=Path(self.database).resolve():
            raise ValueError("Academy and SuccessionRegistry must share one database")
        if owner_sessions is None or runtime_sessions is None or artifact_vault is None:
            raise ValueError("Trusted Owner, runtime and encrypted artifact authorities are required")
        if Path(owner_sessions.database).resolve()!=Path(self.database).resolve():
            raise ValueError("Academy and OwnerSessionAuthority must share one canonical database")
        if Path(runtime_sessions.database).resolve()!=Path(self.database).resolve():
            raise ValueError("Academy and RuntimeSessionAuthority must share one canonical database")
        if getattr(owner_sessions,"owner_id",None)!="FGT":
            raise ValueError("Academy requires the canonical FGT Owner authority")
        root=Path(__file__).resolve().parents[2]
        self.curriculum_path=Path(curriculum_path) if curriculum_path else root/"config"/"academy_curriculum.json"
        self.mentorship_policy_path=Path(mentorship_policy_path) if mentorship_policy_path else root/"config"/"mentorship_policy.json"
        self.mentorship_policy=json.loads(self.mentorship_policy_path.read_text(encoding="utf-8"))
        self.taxonomy=json.loads((root/"config"/"skill_taxonomy.json").read_text(encoding="utf-8"))
        self.known_skills={s for domain in self.taxonomy.get("domains",[]) for s in domain.get("skills",[])}
        departments=json.loads((root/"config"/"departments.json").read_text(encoding="utf-8"))
        self.known_departments={d["id"] for d in departments.get("departments",[])}
        self._init_schema();self._seed_curricula()

    def _init_schema(self):
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS academy_curriculum_versions(
                curriculum_id TEXT NOT NULL,version INTEGER NOT NULL,title TEXT NOT NULL,department TEXT NOT NULL,
                definition_json TEXT NOT NULL,definition_hash TEXT NOT NULL,created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,PRIMARY KEY(curriculum_id,version))""")
            db.execute("""CREATE TABLE IF NOT EXISTS academy_enrollments(
                enrollment_id TEXT PRIMARY KEY,agent_id TEXT NOT NULL,curriculum_id TEXT NOT NULL,
                curriculum_version INTEGER NOT NULL,created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS academy_enrollment_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,enrollment_id TEXT NOT NULL,state TEXT NOT NULL,
                actor_id TEXT NOT NULL,reason_ref TEXT,created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS academy_assessment_attempts(
                assessment_id TEXT PRIMARY KEY,enrollment_id TEXT NOT NULL,agent_id TEXT NOT NULL,
                assessor_id TEXT NOT NULL,skill_id TEXT NOT NULL,score REAL NOT NULL,sample_size INTEGER NOT NULL,
                rubric_version TEXT NOT NULL,benchmark_version TEXT NOT NULL,evidence_refs_json TEXT NOT NULL,
                state TEXT NOT NULL,assessor_runtime_version TEXT NOT NULL,created_at TEXT NOT NULL)""")
            assessment_columns={row[1] for row in db.execute("PRAGMA table_info(academy_assessment_attempts)")}
            if "rubric_scores_json" not in assessment_columns:
                db.execute("ALTER TABLE academy_assessment_attempts ADD COLUMN rubric_scores_json TEXT NOT NULL DEFAULT '{}'")
            db.execute("""CREATE TABLE IF NOT EXISTS academy_certifications(
                certificate_record_id TEXT PRIMARY KEY,agent_id TEXT NOT NULL,certification_id TEXT NOT NULL,
                curriculum_id TEXT NOT NULL,curriculum_version INTEGER NOT NULL,skill_ids_json TEXT NOT NULL,
                level TEXT NOT NULL,assessment_id TEXT NOT NULL,issued_by TEXT NOT NULL,
                issued_at TEXT NOT NULL,expires_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS academy_certification_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,certificate_record_id TEXT NOT NULL,
                state TEXT NOT NULL,actor_id TEXT NOT NULL,reason_ref TEXT,created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS academy_mentorship_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,assignment_id TEXT NOT NULL,learner_id TEXT NOT NULL,
                mentor_id TEXT NOT NULL,skill_id TEXT NOT NULL,state TEXT NOT NULL,actor_id TEXT NOT NULL,
                evidence_ref TEXT NOT NULL,created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS academy_promotion_proposals(
                proposal_id TEXT PRIMARY KEY,agent_id TEXT NOT NULL,department TEXT NOT NULL,
                proposed_state TEXT NOT NULL,rationale TEXT NOT NULL,evidence_refs_json TEXT NOT NULL,
                created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS academy_promotion_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,proposal_id TEXT NOT NULL,state TEXT NOT NULL,
                actor_id TEXT NOT NULL,reason_ref TEXT NOT NULL,created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS academy_succession_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,role_id TEXT NOT NULL,event_type TEXT NOT NULL,
                actor_id TEXT NOT NULL,subject_agent_id TEXT,payload_json TEXT NOT NULL,created_at TEXT NOT NULL)""")
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS academy_certificate_assessment_unique ON academy_certifications(assessment_id)")
            for table in ("academy_curriculum_versions","academy_enrollments","academy_assessment_attempts",
                          "academy_certifications","academy_promotion_proposals",
                          "academy_enrollment_events","academy_certification_events",
                          "academy_mentorship_events","academy_promotion_events","academy_succession_events"):
                db.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_no_update BEFORE UPDATE ON {table} BEGIN SELECT RAISE(ABORT,'{table} is append-only'); END")
                db.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_no_delete BEFORE DELETE ON {table} BEGIN SELECT RAISE(ABORT,'{table} is append-only'); END")

    def _owner(self,token:str,*,_connection:sqlite3.Connection|None=None):
        try:identity=self.owner_sessions.verify(token,_connection=_connection)
        except Exception as exc:raise AcademyDenied("Authenticated FGT Owner session required") from exc
        if identity.owner_id!="FGT":raise AcademyDenied("Only FGT may perform this Academy action")
        return identity

    def _agent(self,token:str,*,_connection:sqlite3.Connection|None=None):
        try:return self.runtime_sessions.verify(token,_connection=_connection)
        except Exception as exc:raise AcademyDenied("Valid runtime agent session required") from exc

    def _validate_course(self,course:dict[str,Any]):
        required=("curriculum_id","version","title","department","skill_ids","prerequisites",
            "rubric_version","benchmark_version","minimum_score","minimum_sample_size",
            "certification_id","certification_level","validity_days","modules","assessment")
        if not isinstance(course,dict) or any(k not in course for k in required):
            raise ValueError("Curriculum definition is incomplete")
        if not isinstance(course["curriculum_id"],str) or not re.fullmatch(r"[A-Z0-9_-]{3,64}",course["curriculum_id"]):
            raise ValueError("Invalid curriculum identifier")
        if isinstance(course["version"],bool) or not isinstance(course["version"],int) or course["version"]<1:
            raise ValueError("Curriculum version must be positive")
        for key in ("title","department","rubric_version","benchmark_version","certification_id","certification_level"):
            if not isinstance(course[key],str) or not course[key].strip() or len(course[key])>256:
                raise ValueError("Curriculum text fields must be non-empty and bounded")
        if course["department"] not in self.known_departments:
            raise ValueError("Curriculum department is not in the canonical department registry")
        if not isinstance(course["skill_ids"],list) or len(course["skill_ids"])!=1 or course["skill_ids"][0] not in self.known_skills:
            raise ValueError("Each curriculum version must certify exactly one skill present in the canonical taxonomy")
        if not isinstance(course["prerequisites"],list) or any(not isinstance(x,str) for x in course["prerequisites"]):
            raise ValueError("Curriculum prerequisites must be certification identifiers")
        if isinstance(course["minimum_score"],bool) or not isinstance(course["minimum_score"],(int,float)) or not 0<=course["minimum_score"]<=1:
            raise ValueError("minimum_score must be between 0 and 1")
        if isinstance(course["minimum_sample_size"],bool) or not isinstance(course["minimum_sample_size"],int) or course["minimum_sample_size"]<1:
            raise ValueError("minimum_sample_size must be positive")
        if isinstance(course["validity_days"],bool) or not isinstance(course["validity_days"],int) or not 1<=course["validity_days"]<=1095:
            raise ValueError("validity_days must be between 1 and 1095")
        if not isinstance(course["modules"],list) or not course["modules"]:
            raise ValueError("Curriculum requires versioned modules")
        module_ids=[m.get("id") for m in course["modules"] if isinstance(m,dict)]
        if (len(module_ids)!=len(course["modules"]) or any(not isinstance(x,str) or not x.strip() for x in module_ids)
            or len(set(module_ids))!=len(module_ids)
            or any(not isinstance(m.get("title"),str) or not m["title"].strip() for m in course["modules"])):
            raise ValueError("Curriculum modules require unique identifiers and non-empty titles")
        if not isinstance(course["assessment"],dict):
            raise ValueError("Assessment definition must be an object")
        if not isinstance(course["assessment"].get("rubric_dimensions"),list) or not course["assessment"]["rubric_dimensions"]:
            raise ValueError("Assessment rubric dimensions are required")
        if (course["assessment"].get("mode")!="independent_evidence_review"
            or course["assessment"].get("required_event_type")!="runtime.result.persisted"):
            raise ValueError("Only verified runtime-result evidence review is supported")
        dimensions=course["assessment"].get("rubric_dimensions")
        if not isinstance(dimensions,list) or not dimensions or any(not isinstance(x,str) or not x.strip() for x in dimensions) or len(set(dimensions))!=len(dimensions):
            raise ValueError("Assessment rubric dimensions must be unique non-empty identifiers")

    def _seed_curricula(self):
        data=json.loads(self.curriculum_path.read_text(encoding="utf-8"))
        if data.get("schema_version")!="1.0.0" or not isinstance(data.get("curricula"),list):
            raise ValueError("Unsupported Academy curriculum manifest")
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            for course in data["curricula"]:
                self._validate_course(course);encoded=canonical_json(course)
                digest=hashlib.sha256(encoded.encode()).hexdigest()
                inserted=db.execute("""INSERT OR IGNORE INTO academy_curriculum_versions
                    (curriculum_id,version,title,department,definition_json,definition_hash,created_by,created_at)
                    VALUES(?,?,?,?,?,?,?,?)""",(course["curriculum_id"],course["version"],course["title"],
                    course["department"],encoded,digest,"WI_CONFIG",now)).rowcount
                stored=db.execute("""SELECT definition_hash FROM academy_curriculum_versions
                    WHERE curriculum_id=? AND version=?""",(course["curriculum_id"],course["version"])).fetchone()
                if stored is None or stored[0]!=digest:
                    raise AcademyDenied("Seeded curriculum version conflicts with its immutable content digest")
                if inserted:self.ledger.append_in_transaction(db,actor_id="WI_CONFIG",
                    actor_version="curriculum-manifest",domain="academy",event_type="academy.curriculum.seeded",
                    aggregate_id=course["curriculum_id"],correlation_id=str(course["version"]),
                    payload={"definition_hash":digest,"permissions_changed":False})

    def grant_assessor_artifact_access(self,*,owner_token:str,
            artifact_ref:str,learner_id:str,assessor_id:str,department:str,
            review_case_id:str,reason_ref:str)->dict[str,Any]:
        self._owner(owner_token)
        return self.artifact_vault.grant_review_access(owner_token=owner_token,
            artifact_ref=artifact_ref,learner_id=learner_id,assessor_id=assessor_id,
            department=department,review_case_id=review_case_id,reason_ref=reason_ref)

    def revoke_assessor_artifact_access(self,*,owner_token:str,grant_id:str,
                                        reason_ref:str)->dict[str,Any]:
        self._owner(owner_token)
        return self.artifact_vault.revoke_review_access(owner_token=owner_token,
            grant_id=grant_id,reason_ref=reason_ref)

    def publish_curriculum(self,*,owner_token:str,course:dict[str,Any])->dict[str,Any]:
        owner=self._owner(owner_token);self._validate_course(course)
        encoded=canonical_json(course);digest=hashlib.sha256(encoded.encode()).hexdigest();now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            current=db.execute("SELECT MAX(version) FROM academy_curriculum_versions WHERE curriculum_id=?",
                (course["curriculum_id"],)).fetchone()[0] or 0
            if course["version"]!=current+1:raise AcademyDenied("Curriculum changes require the next immutable version")
            db.execute("""INSERT INTO academy_curriculum_versions VALUES(?,?,?,?,?,?,?,?)""",
                (course["curriculum_id"],course["version"],course["title"],course["department"],
                 encoded,digest,owner.owner_id,now))
            self.ledger.append_in_transaction(db,actor_id=owner.owner_id,actor_version="owner-session",
                domain="academy",event_type="academy.curriculum.published",aggregate_id=course["curriculum_id"],
                correlation_id=str(course["version"]),payload={"definition_hash":digest,
                    "permissions_changed":False})
        return {"curriculum_id":course["curriculum_id"],"version":course["version"],
            "definition_hash":digest,"published":True,"permissions_changed":False}

    def _course(self,curriculum_id:str,version:int)->dict[str,Any]:
        with closing(sqlite3.connect(self.database)) as db, db:
            row=db.execute("SELECT definition_json FROM academy_curriculum_versions WHERE curriculum_id=? AND version=?",
                (curriculum_id,version)).fetchone()
        if row is None:raise KeyError((curriculum_id,version))
        return json.loads(row[0])

    def list_curricula(self,*,agent_token:str|None=None,owner_token:str|None=None)->list[dict[str,Any]]:
        if not owner_token and not agent_token:raise AcademyDenied("Owner or agent session required")
        departments=None
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            if owner_token:self._owner(owner_token,_connection=db)
            else:
                _,principal=self._agent(agent_token,_connection=db)
                departments=set(principal.departments)
            rows=db.execute("""SELECT curriculum_id,version,title,department,definition_hash,created_at
                FROM academy_curriculum_versions ORDER BY curriculum_id,version DESC""").fetchall()
        result=[];seen=set()
        for row in rows:
            if row[0] in seen:continue
            seen.add(row[0])
            if departments is None or row[3] in departments:
                result.append(dict(zip(("curriculum_id","version","title","department","definition_hash","created_at"),row)))
        return result

    def enroll(self,*,agent_token:str,enrollment_id:str,curriculum_id:str,version:int)->dict[str,Any]:
        _,principal=self._agent(agent_token);course=self._course(curriculum_id,version)
        if course["department"] not in principal.departments:raise AcademyDenied("Agent is outside curriculum department")
        active=self._active_certifications(principal.agent_id)
        missing=[req for req in course["prerequisites"] if not any(c["certification_id"]==req for c in active)]
        if missing:raise AcademyDenied("Curriculum prerequisites are not satisfied: "+", ".join(missing))
        if not isinstance(enrollment_id,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{3,128}",enrollment_id):
            raise ValueError("Invalid enrollment identifier")
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _,principal=self._agent(agent_token,_connection=db)
            if course["department"] not in principal.departments:
                raise AcademyDenied("Agent department scope changed before enrollment commit")
            active_rows=db.execute("""SELECT c.certification_id,c.expires_at,e.state
                FROM academy_certifications c JOIN academy_certification_events e
                ON e.event_id=(SELECT MAX(e2.event_id) FROM academy_certification_events e2
                    WHERE e2.certificate_record_id=c.certificate_record_id)
                WHERE c.agent_id=?""",(principal.agent_id,)).fetchall()
            active_ids={row[0] for row in active_rows if row[2]=="ISSUED" and not self._expired(row[1])}
            missing=[req for req in course["prerequisites"] if req not in active_ids]
            if missing:raise AcademyDenied("Curriculum prerequisites are not satisfied: "+", ".join(missing))
            db.execute("INSERT INTO academy_enrollments VALUES(?,?,?,?,?)",
                (enrollment_id,principal.agent_id,curriculum_id,version,now))
            db.execute("""INSERT INTO academy_enrollment_events(enrollment_id,state,actor_id,reason_ref,created_at)
                VALUES(?,?,?,?,?)""",(enrollment_id,"ENROLLED",principal.agent_id,"agent-self-enrollment",now))
            self.ledger.append_in_transaction(db,actor_id=principal.agent_id,actor_version=principal.runtime_version,
                domain=course["department"],event_type="academy.enrollment.created",aggregate_id=enrollment_id,
                correlation_id=curriculum_id,payload={"agent_id":principal.agent_id,"curriculum_version":version,
                    "permissions_changed":False})
        return {"enrollment_id":enrollment_id,"agent_id":principal.agent_id,
            "curriculum_id":curriculum_id,"state":"ENROLLED","permissions_changed":False}

    def _verify_evidence(self,*,learner_id:str,assessor_id:str,department:str,
                         evidence_refs:list[str],minimum_samples:int,
                         review_case_id:str|None=None,assessor_token:str|None=None,
                         owner_token:str|None=None)->list[dict[str,Any]]:
        if isinstance(minimum_samples,bool) or not isinstance(minimum_samples,int) or minimum_samples<1:
            raise AcademyEvidenceDenied("Minimum evidence sample count must be positive")
        if not isinstance(evidence_refs,list) or len(evidence_refs)>200:
            raise AcademyEvidenceDenied("Evidence references must be a bounded list")
        event_ids=[];artifact_refs=[]
        for ref in evidence_refs:
            if not isinstance(ref,str):raise AcademyEvidenceDenied("Evidence reference is invalid")
            if ref.startswith("event:") and ref[6:].isdigit():event_ids.append(int(ref[6:]))
            elif ref.startswith("artifact:"):artifact_refs.append(ref[9:])
            else:raise AcademyEvidenceDenied("Only canonical event: and artifact: references are accepted")
        if len(set(event_ids))<minimum_samples or not artifact_refs:
            raise AcademyEvidenceDenied("Assessment requires distinct canonical runtime events and encrypted artifacts")
        artifact_set=set(artifact_refs);verified=[]
        for event_id in sorted(set(event_ids)):
            with closing(sqlite3.connect(self.database)) as db, db:
                event=db.execute("""SELECT actor_id,domain,event_type,aggregate_id,payload_json
                    FROM ledger_events WHERE event_id=?""",(event_id,)).fetchone()
            if event is None or event[0]!=learner_id or event[1]!=department or event[2]!="runtime.result.persisted":
                raise AcademyEvidenceDenied("Evidence event is not a runtime result owned by the learner in this department")
            payload=json.loads(event[4]);run_id=payload.get("run_id");artifact_hash=payload.get("artifact_hash")
            if not isinstance(run_id,str) or not isinstance(artifact_hash,str) or not (
                artifact_hash in artifact_set or "sha256:"+artifact_hash in artifact_set):
                raise AcademyEvidenceDenied("Runtime event does not bind to a supplied artifact reference")
            with closing(sqlite3.connect(self.database)) as db, db:
                run=db.execute("""SELECT task_id,agent_id,status,artifact_ref,artifact_hash
                    FROM runtime_runs WHERE run_id=?""",(run_id,)).fetchone()
                if run is None:raise AcademyEvidenceDenied("Runtime run record is missing")
                task=db.execute("""SELECT mission_id,department,assigned_agent_id,status
                    FROM task_queue WHERE task_id=?""",(run[0],)).fetchone()
                if task is None or task[1]!=department or task[2]!=learner_id or task[3]!="COMPLETED":
                    raise AcademyEvidenceDenied("Task is not independently completed for the learner")
                mission=db.execute("SELECT department FROM missions WHERE mission_id=?",(task[0],)).fetchone()
                artifact=db.execute("""SELECT department,data_class,allowed_agents_json,expires_at,enabled,encryption_state
                    FROM protected_artifacts WHERE digest=?""",(artifact_hash,)).fetchone()
            if run[1]!=learner_id or run[2]!="COMPLETED" or run[4]!=artifact_hash:
                raise AcademyEvidenceDenied("Runtime run is not a completed, matching learner result")
            if mission is None or mission[0]!=department:
                raise AcademyEvidenceDenied("Mission department does not match the assessment")
            if artifact is None or artifact[0]!=department or artifact[4]!=1 or artifact[5]!="ENCRYPTED":
                raise AcademyEvidenceDenied("Encrypted artifact is missing or disabled")
            try:expires=datetime.fromisoformat(artifact[3].replace("Z","+00:00"))
            except Exception as exc:raise AcademyEvidenceDenied("Artifact expiry timestamp is invalid") from exc
            if expires<=datetime.now(timezone.utc):raise AcademyEvidenceDenied("Evidence artifact has expired")
            allowed=json.loads(artifact[2])
            if learner_id not in allowed:
                raise AcademyEvidenceDenied("Learner must own the runtime artifact ACL")
            if assessor_id in allowed:
                try:
                    if assessor_token is not None:
                        value=self.artifact_vault.get(run[3],agent_id=assessor_id,
                            department=department,max_data_class="INTERNAL",agent_token=assessor_token)
                    elif owner_token is not None:
                        value=self.artifact_vault.get_owner(run[3],owner_id="FGT",owner_token=owner_token)
                    else:
                        raise AcademyEvidenceDenied("A live assessor or Owner session is required to read assessment evidence")
                except PermissionError as exc:
                    raise AcademyEvidenceDenied("Live authority could not authorize this evidence read") from exc
            else:
                if not review_case_id:
                    raise AcademyEvidenceDenied("An exact review-case identifier is required for delegated artifact access")
                get_for_review=getattr(self.artifact_vault,"get_for_review",None)
                if not callable(get_for_review):
                    raise AcademyEvidenceDenied("An Owner-authorized, review-case-bound artifact grant is required")
                try:
                    value=get_for_review(artifact_ref=run[3],assessor_id=assessor_id,
                        department=department,learner_id=learner_id,review_case_id=review_case_id,
                        assessor_token=assessor_token,owner_token=owner_token)
                except PermissionError as exc:
                    raise AcademyEvidenceDenied("Assessor has no active grant for this exact review case") from exc
            if hashlib.sha256(canonical_json(value).encode()).hexdigest()!=artifact_hash:
                raise AcademyEvidenceDenied("Artifact digest verification failed")
            verified.append({"event_id":event_id,"run_id":run_id,"artifact_hash":artifact_hash,"task_id":run[0]})
        return verified

    def record_assessment(self,*,assessor_token:str,assessment_id:str,enrollment_id:str,
                          skill_id:str,rubric_scores:dict[str,float],evidence_refs:list[str])->dict[str,Any]:
        _,assessor=self._agent(assessor_token)
        if not isinstance(assessment_id,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{3,128}",assessment_id):
            raise ValueError("Invalid assessment identifier")
        if not (self.ASSESSOR_SKILLS & set(assessor.skills)):raise AcademyDenied("Qualified Academy assessor scope required")
        with closing(sqlite3.connect(self.database)) as db, db:
            row=db.execute("SELECT agent_id,curriculum_id,curriculum_version FROM academy_enrollments WHERE enrollment_id=?",
                (enrollment_id,)).fetchone()
        if row is None:raise KeyError(enrollment_id)
        learner_id,curriculum_id,version=row;course=self._course(curriculum_id,version)
        if learner_id==assessor.agent_id:raise AcademyDenied("Self-assessment is prohibited")
        if course["department"] not in assessor.departments or skill_id not in course["skill_ids"]:
            raise AcademyDenied("Assessor department or skill is outside curriculum scope")
        required_dimensions=course["assessment"]["rubric_dimensions"]
        if not isinstance(rubric_scores,dict) or set(rubric_scores)!=set(required_dimensions):
            raise ValueError("Rubric scores must contain every required dimension and no extras")
        normalized={}
        for dimension,value in rubric_scores.items():
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not 0<=value<=1:
                raise ValueError("Each rubric score must be between 0 and 1")
            normalized[dimension]=float(value)
        score=round(sum(normalized.values())/len(required_dimensions),4)
        verified=self._verify_evidence(learner_id=learner_id,assessor_id=assessor.agent_id,
            department=course["department"],evidence_refs=evidence_refs,minimum_samples=course["minimum_sample_size"],
            review_case_id=assessment_id,assessor_token=assessor_token)
        sample_size=len(verified)
        state="PASSED" if score>=course["minimum_score"] else "FAILED";now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _,assessor=self._agent(assessor_token,_connection=db)
            if not (self.ASSESSOR_SKILLS & set(assessor.skills)) or course["department"] not in assessor.departments:
                raise AcademyDenied("Assessor authority or department scope changed before assessment commit")
            db.execute("""INSERT INTO academy_assessment_attempts
                (assessment_id,enrollment_id,agent_id,assessor_id,skill_id,score,sample_size,
                 rubric_version,benchmark_version,evidence_refs_json,state,assessor_runtime_version,
                 created_at,rubric_scores_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (assessment_id,enrollment_id,learner_id,assessor.agent_id,skill_id,score,sample_size,
                 course["rubric_version"],course["benchmark_version"],canonical_json(evidence_refs),
                 state,assessor.runtime_version,now,canonical_json(normalized)))
            db.execute("""INSERT INTO academy_enrollment_events(enrollment_id,state,actor_id,reason_ref,created_at)
                VALUES(?,?,?,?,?)""",(enrollment_id,"ASSESSMENT_"+state,assessor.agent_id,assessment_id,now))
            self.ledger.append_in_transaction(db,actor_id=assessor.agent_id,actor_version=assessor.runtime_version,
                domain=course["department"],event_type="academy.assessment.recorded",aggregate_id=assessment_id,
                correlation_id=enrollment_id,payload={"learner_id":learner_id,"skill_id":skill_id,
                    "score":score,"sample_size":sample_size,"rubric_scores":normalized,"state":state,"evidence_count":len(verified),
                    "rubric_version":course["rubric_version"],"benchmark_version":course["benchmark_version"],
                    "permissions_changed":False})
            # Academy assessment, derived skill projection and both ledger events
            # share this write transaction. Any failure rolls the entire unit back.
            self.knowledge_registry.record_assessment_in_transaction(db,
                assessment_id=assessment_id,learner_id=learner_id,skill_id=skill_id,
                evaluator_id=assessor.agent_id,rubric_version=course["rubric_version"],
                score=float(score),sample_size=sample_size,evidence_ref=evidence_refs[0],
                runtime_version=assessor.runtime_version,actor_id=assessor.agent_id)
        return {"assessment_id":assessment_id,"learner_id":learner_id,"skill_id":skill_id,
            "state":state,"score":score,"sample_size":sample_size,"rubric_scores":normalized,
            "verified_evidence_count":len(verified),"permissions_changed":False}

    def issue_certificate(self,*,owner_token:str,certificate_record_id:str,
                          assessment_id:str,approval_ref:str)->dict[str,Any]:
        owner=self._owner(owner_token)
        if not isinstance(certificate_record_id,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{3,128}",certificate_record_id):
            raise ValueError("Invalid certificate record identifier")
        if not isinstance(approval_ref,str) or not approval_ref.strip() or len(approval_ref)>512:
            raise ValueError("Owner approval reference required and bounded")
        with closing(sqlite3.connect(self.database)) as db, db:
            row=db.execute("""SELECT a.agent_id,a.assessor_id,a.skill_id,a.state,a.rubric_version,
                a.benchmark_version,a.evidence_refs_json,a.assessor_runtime_version,a.sample_size,a.rubric_scores_json,
                e.curriculum_id,e.curriculum_version FROM academy_assessment_attempts a
                JOIN academy_enrollments e ON e.enrollment_id=a.enrollment_id WHERE a.assessment_id=?""",
                (assessment_id,)).fetchone()
        if row is None:raise KeyError(assessment_id)
        agent_id,assessor_id,skill_id,state,rubric,benchmark,evidence_json,assessor_version,sample_size,rubric_scores_json,curriculum_id,version=row
        if state!="PASSED" or agent_id==assessor_id:raise AcademyDenied("Only independently passed assessments may be certified")
        course=self._course(curriculum_id,version)
        if skill_id not in course["skill_ids"]:raise AcademyDenied("Assessment skill does not match curriculum certification")
        if any(cert["certification_id"]==course["certification_id"] for cert in self._active_certifications(agent_id)):
            raise AcademyDenied("Agent already holds an active certificate for this curriculum")
        evidence_refs=json.loads(evidence_json)
        verified=self._verify_evidence(learner_id=agent_id,assessor_id=assessor_id,
            department=course["department"],evidence_refs=evidence_refs,
            minimum_samples=course["minimum_sample_size"],review_case_id=assessment_id,owner_token=owner_token)
        if len(verified)<sample_size:raise AcademyEvidenceDenied("Assessment evidence is no longer fully verifiable")
        now=datetime.now(timezone.utc);expires=(now+timedelta(days=course["validity_days"])).isoformat()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            existing=db.execute("""SELECT c.expires_at FROM academy_certifications c
                JOIN academy_certification_events e ON e.event_id=(SELECT MAX(e2.event_id)
                    FROM academy_certification_events e2 WHERE e2.certificate_record_id=c.certificate_record_id)
                WHERE c.agent_id=? AND c.certification_id=? AND e.state='ISSUED'""",
                (agent_id,course["certification_id"])).fetchall()
            if any(not self._expired(item[0]) for item in existing):
                raise AcademyDenied("Agent already holds an active certificate for this curriculum")
            db.execute("INSERT INTO academy_certifications VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (certificate_record_id,agent_id,course["certification_id"],curriculum_id,version,
                 canonical_json(course["skill_ids"]),course["certification_level"],assessment_id,
                 owner.owner_id,now.isoformat(),expires))
            db.execute("""INSERT INTO academy_certification_events
                (certificate_record_id,state,actor_id,reason_ref,created_at) VALUES(?,?,?,?,?)""",
                (certificate_record_id,"ISSUED",owner.owner_id,approval_ref,now.isoformat()))
            enrollment_id=db.execute("SELECT enrollment_id FROM academy_assessment_attempts WHERE assessment_id=?",
                (assessment_id,)).fetchone()[0]
            db.execute("""INSERT INTO academy_enrollment_events(enrollment_id,state,actor_id,reason_ref,created_at)
                VALUES(?,?,?,?,?)""",(enrollment_id,"CERTIFIED",owner.owner_id,certificate_record_id,now.isoformat()))
            self.ledger.append_in_transaction(db,actor_id=owner.owner_id,actor_version="owner-session",
                domain=course["department"],event_type="academy.certification.issued",
                aggregate_id=certificate_record_id,correlation_id=assessment_id,
                payload={"agent_id":agent_id,"certification_id":course["certification_id"],
                    "curriculum_id":curriculum_id,"curriculum_version":version,"level":course["certification_level"],
                    "expires_at":expires,"approval_ref":approval_ref,"permissions_changed":False})
            # Certificate, enrollment projection, audit event and verified career skill
            # are one atomic write. A failed career projection cannot leave a misleading certificate.
            self.career_service.record_in_transaction(db,agent_id=agent_id,
                event_type="career.skill.verified",actor_id=owner.owner_id,
                actor_version="owner-session",department=course["department"],
                payload={"skill_id":skill_id,"rubric_version":rubric,"benchmark_version":benchmark,
                    "evidence_ref":evidence_refs[0],"assessor_id":assessor_id,
                    "runtime_version":assessor_version,"sample_size":sample_size,"status":"VERIFIED",
                    "certificate_record_id":certificate_record_id,"permissions_changed":False})
        return {"certificate_record_id":certificate_record_id,"agent_id":agent_id,
            "certification_id":course["certification_id"],"level":course["certification_level"],
            "expires_at":expires,"state":"ISSUED","permissions_changed":False}

    @staticmethod
    def _expired(value:str)->bool:
        try:return datetime.fromisoformat(value.replace("Z","+00:00"))<=datetime.now(timezone.utc)
        except Exception:return True

    def _active_certifications(self,agent_id:str)->list[dict[str,Any]]:
        with closing(sqlite3.connect(self.database)) as db, db:
            rows=db.execute("""SELECT c.certificate_record_id,c.certification_id,c.curriculum_id,
                c.curriculum_version,c.skill_ids_json,c.level,c.expires_at,e.state
                FROM academy_certifications c JOIN academy_certification_events e
                ON e.event_id=(SELECT MAX(e2.event_id) FROM academy_certification_events e2
                    WHERE e2.certificate_record_id=c.certificate_record_id)
                WHERE c.agent_id=? ORDER BY c.issued_at DESC""",(agent_id,)).fetchall()
        result=[]
        for row in rows:
            if row[7]=="ISSUED" and not self._expired(row[6]):
                result.append({"certificate_record_id":row[0],"certification_id":row[1],
                    "curriculum_id":row[2],"curriculum_version":row[3],"skill_ids":json.loads(row[4]),
                    "level":row[5],"expires_at":row[6],"state":"ISSUED"})
        return result

    def revoke_certificate(self,*,owner_token:str,certificate_record_id:str,reason_ref:str)->dict[str,Any]:
        owner=self._owner(owner_token)
        if not isinstance(certificate_record_id,str) or not certificate_record_id.strip():
            raise ValueError("Certificate record identifier required")
        if not isinstance(reason_ref,str) or not reason_ref.strip() or len(reason_ref)>512:
            raise ValueError("Revocation reason reference required and bounded")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            row=db.execute("SELECT agent_id,curriculum_id,curriculum_version,skill_ids_json,assessment_id FROM academy_certifications WHERE certificate_record_id=?",
                (certificate_record_id,)).fetchone()
            if row is None:raise KeyError(certificate_record_id)
            latest=db.execute("SELECT state FROM academy_certification_events WHERE certificate_record_id=? ORDER BY event_id DESC LIMIT 1",
                (certificate_record_id,)).fetchone()
            if latest is None or latest[0]!="ISSUED":raise AcademyDenied("Only active certificates can be revoked")
            course=self._course(row[1],row[2])
            now=utc_now()
            db.execute("""INSERT INTO academy_certification_events
                (certificate_record_id,state,actor_id,reason_ref,created_at) VALUES(?,?,?,?,?)""",
                (certificate_record_id,"REVOKED",owner.owner_id,reason_ref,now))
            enrollment=db.execute("SELECT enrollment_id FROM academy_assessment_attempts WHERE assessment_id=?",
                (row[4],)).fetchone()
            if enrollment:
                db.execute("""INSERT INTO academy_enrollment_events(enrollment_id,state,actor_id,reason_ref,created_at)
                    VALUES(?,?,?,?,?)""",(enrollment[0],"CERTIFICATION_REVOKED",owner.owner_id,reason_ref,now))
            self.ledger.append_in_transaction(db,actor_id=owner.owner_id,actor_version="owner-session",
                domain=course["department"],event_type="academy.certification.revoked",
                aggregate_id=certificate_record_id,correlation_id=certificate_record_id,
                payload={"agent_id":row[0],"reason_ref":reason_ref,"permissions_changed":False})
            # Revocation and every derived stale-skill event commit or roll back together.
            for skill in json.loads(row[3]):
                self.career_service.record_in_transaction(db,agent_id=row[0],
                    event_type="career.skill.staled",actor_id=owner.owner_id,
                    actor_version="owner-session",department=course["department"],
                    payload={"skill_id":skill,"reason_ref":reason_ref,
                        "certificate_record_id":certificate_record_id})
        return {"certificate_record_id":certificate_record_id,"state":"REVOKED","permissions_changed":False}

    def list_certifications(self,*,owner_token:str|None=None,agent_token:str|None=None)->list[dict[str,Any]]:
        if not owner_token and not agent_token:raise AcademyDenied("Owner or agent session required")
        agent_id=None
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            if owner_token:self._owner(owner_token,_connection=db)
            else:
                _,principal=self._agent(agent_token,_connection=db)
                agent_id=principal.agent_id
            query="""SELECT c.certificate_record_id,c.agent_id,c.certification_id,c.curriculum_id,
                c.curriculum_version,c.level,c.expires_at,e.state FROM academy_certifications c
                JOIN academy_certification_events e ON e.event_id=(SELECT MAX(e2.event_id)
                FROM academy_certification_events e2 WHERE e2.certificate_record_id=c.certificate_record_id)"""
            rows=db.execute(query+(" WHERE c.agent_id=?" if agent_id else "")+" ORDER BY c.issued_at DESC",
                (agent_id,) if agent_id else ()).fetchall()
        result=[]
        for row in rows:
            state=row[7]
            if state=="ISSUED" and self._expired(row[6]):state="EXPIRED"
            result.append(dict(zip(("certificate_record_id","agent_id","certification_id",
                "curriculum_id","curriculum_version","level","expires_at","state"),row))|{"state":state})
        return result

    def assign_mentor(self,*,owner_token:str,assignment_id:str,learner_id:str,mentor_id:str,
                      skill_id:str,department:str,compartment:str,goal:str)->dict[str,Any]:
        owner=self._owner(owner_token)
        if not isinstance(assignment_id,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{3,128}",assignment_id):
            raise ValueError("Invalid mentorship assignment identifier")
        if not isinstance(goal,str) or not goal.strip() or len(goal)>1000:
            raise ValueError("Mentorship goal is required and bounded")
        learner=self.runtime_sessions.get_principal(learner_id)
        mentor=self.runtime_sessions.get_principal(mentor_id)
        if learner_id==mentor_id:raise AcademyDenied("An agent cannot mentor itself")
        if department not in learner.departments or department not in mentor.departments:
            raise AcademyDenied("Mentor and learner must share the authorized department")
        if compartment!="PUBLIC":raise AcademyDenied("Non-PUBLIC mentorship requires separately reviewed clearance and sanitization")
        if "mentoring" not in mentor.skills:raise AcademyDenied("Mentor principal lacks mentoring competency scope")
        certificate=next((c for c in self._active_certifications(mentor_id) if skill_id in c["skill_ids"]),None)
        if certificate is None:raise AcademyDenied("Mentor lacks an active certificate for the requested skill")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            certificate_state=db.execute("""SELECT e.state,c.expires_at FROM academy_certifications c
                JOIN academy_certification_events e ON e.event_id=(SELECT MAX(e2.event_id)
                    FROM academy_certification_events e2 WHERE e2.certificate_record_id=c.certificate_record_id)
                WHERE c.certificate_record_id=? AND c.agent_id=? AND c.certification_id=?""",
                (certificate["certificate_record_id"],mentor_id,certificate["certification_id"])).fetchone()
            if certificate_state is None or certificate_state[0]!="ISSUED" or self._expired(certificate_state[1]):
                raise AcademyDenied("Mentor certificate was revoked or expired before assignment")
            learner_active=db.execute("SELECT COUNT(*) FROM mentorship_assignments WHERE learner_id=? AND status='ACTIVE'",
                (learner_id,)).fetchone()[0]
            mentor_active=db.execute("SELECT COUNT(*) FROM mentorship_assignments WHERE mentor_id=? AND status='ACTIVE'",
                (mentor_id,)).fetchone()[0]
            if learner_active>=int(self.mentorship_policy.get("max_primary_mentors",1)):
                raise AcademyDenied("Learner already has the maximum number of primary mentors")
            if mentor_active>=int(self.mentorship_policy.get("max_active_mentees_per_mentor",3)):
                raise AcademyDenied("Mentor workload budget is exhausted")
            result=self.knowledge_registry.assign_mentor_in_transaction(db,
                assignment_id=assignment_id,learner_id=learner_id,mentor_id=mentor_id,
                department=department,goal=goal,
                mentor_evidence_ref=certificate["certificate_record_id"],
                clearance_compatible=True,mentor_evidence_verified=True,actor_id=owner.owner_id)
            db.execute("""INSERT INTO academy_mentorship_events
                (assignment_id,learner_id,mentor_id,skill_id,state,actor_id,evidence_ref,created_at)
                VALUES(?,?,?,?,?,?,?,?)""",(assignment_id,learner_id,mentor_id,skill_id,
                    "ASSIGNED",owner.owner_id,certificate["certificate_record_id"],utc_now()))
            self.ledger.append_in_transaction(db,actor_id=owner.owner_id,actor_version="owner-session",
                domain=department,event_type="academy.mentor.assigned",aggregate_id=assignment_id,
                correlation_id=learner_id,payload={"mentor_id":mentor_id,"skill_id":skill_id,
                    "compartment":compartment,"certificate_record_id":certificate["certificate_record_id"],
                    "permissions_changed":False})
            self.career_service.record_in_transaction(db,agent_id=learner_id,
                event_type="career.mentorship.recorded",actor_id=owner.owner_id,
                actor_version="owner-session",department=department,
                payload={"assignment_id":assignment_id,"mentor_id":mentor_id,"skill_id":skill_id,
                    "relationship":"LEARNER","permissions_changed":False})
            self.career_service.record_in_transaction(db,agent_id=mentor_id,
                event_type="career.mentorship.recorded",actor_id=owner.owner_id,
                actor_version="owner-session",department=department,
                payload={"assignment_id":assignment_id,"learner_id":learner_id,"skill_id":skill_id,
                    "relationship":"MENTOR","permissions_changed":False})
        return result|{"skill_id":skill_id,"compartment":compartment,"permissions_changed":False}

    def propose_promotion(self,*,agent_token:str,proposal_id:str,department:str,
                          proposed_state:str,rationale:str,evidence_refs:list[str])->dict[str,Any]:
        _,agent=self._agent(agent_token)
        if department not in agent.departments:raise AcademyDenied("Agent is outside the proposed department")
        if proposed_state not in CAREER_STATES:raise ValueError("Unknown descriptive career state")
        if not isinstance(proposal_id,str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{3,128}",proposal_id):
            raise ValueError("Invalid promotion proposal identifier")
        if not isinstance(rationale,str) or not rationale.strip() or len(rationale)>2000:
            raise ValueError("Promotion rationale is required and bounded")
        verified=self._verify_evidence(learner_id=agent.agent_id,assessor_id=agent.agent_id,
            department=department,evidence_refs=evidence_refs,minimum_samples=1,
            review_case_id=proposal_id,assessor_token=agent_token)
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _,agent=self._agent(agent_token,_connection=db)
            if department not in agent.departments:
                raise AcademyDenied("Agent department scope changed before promotion proposal commit")
            db.execute("INSERT INTO academy_promotion_proposals VALUES(?,?,?,?,?,?,?)",
                (proposal_id,agent.agent_id,department,proposed_state,rationale,canonical_json(evidence_refs),now))
            db.execute("""INSERT INTO academy_promotion_events(proposal_id,state,actor_id,reason_ref,created_at)
                VALUES(?,?,?,?,?)""",(proposal_id,"PENDING_OWNER_REVIEW",agent.agent_id,"agent-proposal",now))
            self.ledger.append_in_transaction(db,actor_id=agent.agent_id,actor_version=agent.runtime_version,
                domain=department,event_type="academy.promotion.proposed",aggregate_id=proposal_id,
                correlation_id=agent.agent_id,payload={"proposed_state":proposed_state,
                    "evidence_count":len(verified),"permissions_changed":False})
        return {"proposal_id":proposal_id,"state":"PENDING_OWNER_REVIEW","permissions_changed":False}

    def review_promotion(self,*,owner_token:str,proposal_id:str,decision:str,reason_ref:str)->dict[str,Any]:
        owner=self._owner(owner_token)
        if decision not in {"APPROVE","REJECT"}:raise ValueError("decision must be APPROVE or REJECT")
        if not isinstance(reason_ref,str) or not reason_ref.strip() or len(reason_ref)>512:
            raise ValueError("Review reason reference required and bounded")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            row=db.execute("SELECT agent_id,department,proposed_state FROM academy_promotion_proposals WHERE proposal_id=?",
                (proposal_id,)).fetchone()
            if row is None:raise KeyError(proposal_id)
            latest=db.execute("SELECT state FROM academy_promotion_events WHERE proposal_id=? ORDER BY event_id DESC LIMIT 1",
                (proposal_id,)).fetchone()
            if latest is None or latest[0]!="PENDING_OWNER_REVIEW":raise AcademyDenied("Promotion proposal is not pending")
            state="APPROVED_DESCRIPTIVE_STATE" if decision=="APPROVE" else "REJECTED"
            db.execute("""INSERT INTO academy_promotion_events(proposal_id,state,actor_id,reason_ref,created_at)
                VALUES(?,?,?,?,?)""",(proposal_id,state,owner.owner_id,reason_ref,utc_now()))
            self.ledger.append_in_transaction(db,actor_id=owner.owner_id,actor_version="owner-session",
                domain=row[1],event_type="academy.promotion.reviewed",aggregate_id=proposal_id,
                correlation_id=row[0],payload={"decision":decision,"proposed_state":row[2],
                    "permissions_changed":False})
            if decision=="APPROVE":
                self.career_service.record_in_transaction(db,agent_id=row[0],
                    event_type="career.state.changed",actor_id=owner.owner_id,
                    actor_version="owner-session",department=row[1],
                    payload={"state":row[2],"reason":reason_ref,"promotion_proposal_id":proposal_id,
                        "permissions_changed":False})
        return {"proposal_id":proposal_id,"state":state,"permissions_changed":False}

    def create_succession_role(self,*,owner_token:str,role_id:str,title:str,department:str,
                               incumbent_agent_id:str,criticality:str)->dict[str,Any]:
        owner=self._owner(owner_token)
        incumbent=self.runtime_sessions.get_principal(incumbent_agent_id)
        if department not in incumbent.departments:
            raise AcademyDenied("Incumbent is outside role department")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            result=self.succession_registry.create_role_in_transaction(
                db,role_id=role_id,title=title,department=department,
                incumbent_agent_id=incumbent_agent_id,criticality=criticality,
                actor_id=owner.owner_id)
            self._succession_event(db,role_id,"ROLE_CREATED",owner.owner_id,None,result)
        return result|{"permissions_changed":False}

    def add_succession_candidate(self,*,owner_token:str,role_id:str,candidate_agent_id:str)->dict[str,Any]:
        owner=self._owner(owner_token)
        candidate=self.runtime_sessions.get_principal(candidate_agent_id)
        role=self.succession_registry.get_role(role_id)
        if role["department"] not in candidate.departments:
            raise AcademyDenied("Candidate is outside role department")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            result=self.succession_registry.add_candidate_in_transaction(
                db,role_id=role_id,candidate_agent_id=candidate_agent_id,actor_id=owner.owner_id)
            self._succession_event(db,role_id,"CANDIDATE_ADDED",owner.owner_id,candidate_agent_id,result)
        return result|{"permissions_changed":False}

    def assess_succession(self,*,assessor_token:str,role_id:str,candidate_agent_id:str,
                          evidence_refs:list[str],result:str)->dict[str,Any]:
        _,assessor=self._agent(assessor_token)
        if not (self.ASSESSOR_SKILLS & set(assessor.skills)):
            raise AcademyDenied("Qualified independent assessor required")
        role=self.succession_registry.get_role(role_id)
        if role["department"] not in assessor.departments:
            raise AcademyDenied("Assessor is outside role department")
        self.runtime_sessions.get_principal(candidate_agent_id)
        verified=self._verify_evidence(learner_id=candidate_agent_id,assessor_id=assessor.agent_id,
            department=role["department"],evidence_refs=evidence_refs,minimum_samples=1,
            review_case_id=f"succession:{role_id}:{candidate_agent_id}",assessor_token=assessor_token)
        sample_size=len(verified)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _,assessor=self._agent(assessor_token,_connection=db)
            if not (self.ASSESSOR_SKILLS & set(assessor.skills)) or role["department"] not in assessor.departments:
                raise AcademyDenied("Assessor authority or department scope changed before succession assessment commit")
            assessment=self.succession_registry.assess_readiness_in_transaction(
                db,role_id=role_id,candidate_agent_id=candidate_agent_id,evidence_refs=evidence_refs,
                sample_size=sample_size,assessor_id=assessor.agent_id,
                runtime_version=assessor.runtime_version,result=result,actor_id=assessor.agent_id)
            self._succession_event(db,role_id,"READINESS_ASSESSED",assessor.agent_id,
                candidate_agent_id,{"result":result,"sample_size":sample_size})
        return assessment|{"permissions_changed":False}

    def appoint_successor(self,*,owner_token:str,role_id:str,candidate_agent_id:str,
                          approval_ref:str)->dict[str,Any]:
        owner=self._owner(owner_token)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            result=self.succession_registry.appoint_successor_in_transaction(
                db,role_id=role_id,candidate_agent_id=candidate_agent_id,
                owner_id=owner.owner_id,approval_ref=approval_ref)
            self._succession_event(db,role_id,"SUCCESSOR_RATIFIED",owner.owner_id,
                candidate_agent_id,result)
        return result|{"permissions_changed":False}

    def _succession_event(self,db,role_id:str,event_type:str,actor_id:str,
                          subject_agent_id:str|None,payload:dict[str,Any]):
        if not db.in_transaction:
            raise ValueError("Academy succession event requires an active caller-owned transaction")
        actual=db.execute("PRAGMA database_list").fetchone()[2]
        if not actual or Path(actual).resolve()!=Path(self.database).resolve():
            raise ValueError("Academy succession transaction must use the configured database")
        db.execute("""INSERT INTO academy_succession_events
            (role_id,event_type,actor_id,subject_agent_id,payload_json,created_at)
            VALUES(?,?,?,?,?,?)""",
            (role_id,event_type,actor_id,subject_agent_id,canonical_json(payload),utc_now()))

    def assess_merit(self,*,assessor_token:str,agent_id:str,department:str,
                     evidence_refs:list[str],dimensions:dict[str,float],
                     integrity_flags:list[str]|None=None,
                     review_case_id:str|None=None)->dict[str,Any]:
        _,assessor=self._agent(assessor_token)
        if not (self.ASSESSOR_SKILLS & set(assessor.skills)) or assessor.agent_id==agent_id:
            raise AcademyDenied("Independent qualified merit assessor required")
        if department not in assessor.departments:raise AcademyDenied("Assessor is outside merit department")
        verified=self._verify_evidence(learner_id=agent_id,assessor_id=assessor.agent_id,
            department=department,evidence_refs=evidence_refs,minimum_samples=1,
            review_case_id=review_case_id,assessor_token=assessor_token)
        sample_size=len(verified)
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _,assessor=self._agent(assessor_token,_connection=db)
            if not (self.ASSESSOR_SKILLS & set(assessor.skills)) or assessor.agent_id==agent_id or department not in assessor.departments:
                raise AcademyDenied("Merit assessor authority or department scope changed before commit")
            result=self.merit_engine.assess(agent_id=agent_id,evaluator_id=assessor.agent_id,
                actor_version=assessor.runtime_version,department=department,evidence_refs=evidence_refs,
                sample_size=sample_size,dimensions=dimensions,integrity_flags=integrity_flags,
                _connection=db)
        return result|{"permissions_changed":False}

    def my_progress(self,*,agent_token:str)->dict[str,Any]:
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            _,principal=self._agent(agent_token,_connection=db)
            enrollments=db.execute("""SELECT e.enrollment_id,e.curriculum_id,e.curriculum_version,
                e.created_at,v.state FROM academy_enrollments e JOIN academy_enrollment_events v
                ON v.event_id=(SELECT MAX(v2.event_id) FROM academy_enrollment_events v2
                    WHERE v2.enrollment_id=e.enrollment_id)
                WHERE e.agent_id=? ORDER BY e.created_at DESC""",(principal.agent_id,)).fetchall()
            assessments=db.execute("""SELECT assessment_id,enrollment_id,skill_id,score,state,created_at
                FROM academy_assessment_attempts WHERE agent_id=? ORDER BY created_at DESC""",
                (principal.agent_id,)).fetchall()
        return {"agent_id":principal.agent_id,
            "enrollments":[dict(zip(("enrollment_id","curriculum_id","curriculum_version","created_at","state"),r)) for r in enrollments],
            "assessments":[dict(zip(("assessment_id","enrollment_id","skill_id","score","state","created_at"),r)) for r in assessments],
            "certifications":self.list_certifications(agent_token=agent_token),
            "permissions_changed":False}

    def list_enrollments(self,*,owner_token:str,limit:int=200)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:raise ValueError("limit must be 1..500")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            rows=db.execute("""SELECT e.enrollment_id,e.agent_id,e.curriculum_id,e.curriculum_version,
                e.created_at,v.state FROM academy_enrollments e JOIN academy_enrollment_events v
                ON v.event_id=(SELECT MAX(v2.event_id) FROM academy_enrollment_events v2
                    WHERE v2.enrollment_id=e.enrollment_id) ORDER BY e.created_at DESC LIMIT ?""",(limit,)).fetchall()
        keys=("enrollment_id","agent_id","curriculum_id","curriculum_version","created_at","state")
        return [dict(zip(keys,r)) for r in rows]

    def list_assessments(self,*,owner_token:str,limit:int=200)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:raise ValueError("limit must be 1..500")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            rows=db.execute("""SELECT assessment_id,enrollment_id,agent_id,assessor_id,skill_id,score,
                sample_size,rubric_version,benchmark_version,state,created_at,rubric_scores_json
                FROM academy_assessment_attempts ORDER BY created_at DESC LIMIT ?""",(limit,)).fetchall()
        keys=("assessment_id","enrollment_id","agent_id","assessor_id","skill_id","score",
            "sample_size","rubric_version","benchmark_version","state","created_at","rubric_scores_json")
        return [dict(zip(keys,r))|{"rubric_scores":json.loads(r[11]),"rubric_scores_json":None} for r in rows]

    def list_promotions(self,*,owner_token:str,limit:int=200)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:raise ValueError("limit must be 1..500")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            rows=db.execute("""SELECT p.proposal_id,p.agent_id,p.department,p.proposed_state,p.rationale,
                p.evidence_refs_json,p.created_at,e.state FROM academy_promotion_proposals p
                JOIN academy_promotion_events e ON e.event_id=(SELECT MAX(e2.event_id)
                    FROM academy_promotion_events e2 WHERE e2.proposal_id=p.proposal_id)
                ORDER BY p.created_at DESC LIMIT ?""",(limit,)).fetchall()
        keys=("proposal_id","agent_id","department","proposed_state","rationale","evidence_refs_json","created_at","state")
        return [dict(zip(keys,r))|{"evidence_refs":json.loads(r[5]),"evidence_refs_json":None} for r in rows]

    def list_mentorships(self,*,owner_token:str,limit:int=200)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=500:raise ValueError("limit must be 1..500")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            rows=db.execute("""SELECT assignment_id,learner_id,mentor_id,department,goal,
                mentor_evidence_ref,status,created_at FROM mentorship_assignments
                ORDER BY created_at DESC LIMIT ?""",(limit,)).fetchall()
        keys=("assignment_id","learner_id","mentor_id","department","goal","mentor_evidence_ref","state","created_at")
        return [dict(zip(keys,r)) for r in rows]

    def list_succession_roles(self,*,owner_token:str,limit:int=100)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:raise ValueError("limit must be 1..200")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            ids=[r[0] for r in db.execute("SELECT role_id FROM succession_roles ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]
            roles=[self.succession_registry._get_role(db,role_id)|{"permissions_changed":False} for role_id in ids]
        return roles

    def summary(self,*,owner_token:str)->dict[str,int]:
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            counts={
                "curricula":db.execute("SELECT COUNT(*) FROM academy_curriculum_versions").fetchone()[0],
                "enrollments":db.execute("SELECT COUNT(*) FROM academy_enrollments").fetchone()[0],
                "assessments":db.execute("SELECT COUNT(*) FROM academy_assessment_attempts").fetchone()[0],
                "certificates":db.execute("SELECT COUNT(*) FROM academy_certifications").fetchone()[0],
                "pending_promotions":db.execute("""SELECT COUNT(*) FROM academy_promotion_proposals p
                    JOIN academy_promotion_events e ON e.event_id=(SELECT MAX(e2.event_id)
                    FROM academy_promotion_events e2 WHERE e2.proposal_id=p.proposal_id)
                    WHERE e.state='PENDING_OWNER_REVIEW'""").fetchone()[0],
                "active_mentorships":db.execute("SELECT COUNT(*) FROM mentorship_assignments WHERE status='ACTIVE'").fetchone()[0],
                "succession_roles":db.execute("SELECT COUNT(*) FROM succession_roles").fetchone()[0]}
        return counts
