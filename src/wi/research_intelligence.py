"""Evidence-first external research registry and claim verification.

Sources are metadata snapshots submitted by a trusted host. This module does not fetch URLs.
Political/editorial perspective is descriptive context, never a truth score. Untrusted source
text is not executed or promoted to institutional memory automatically.

Security contract: raw intake/review/promotion methods accept caller-supplied identity strings
and are trusted internal primitives, not authentication boundaries. Only the authenticated
review and promotion facades bind live reviewer/Owner sessions to the mutation transaction.
Do not expose raw methods as HTTP, agent or worker capabilities.
"""
from __future__ import annotations
import hashlib,json,re,sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit
from .ledger import EventLedger,canonical_json,utc_now

_ID=re.compile(r"^[a-z0-9][a-z0-9._-]{1,99}$")
_REL={"SUPPORTS","REFUTES","CONTEXT"}
class ResearchIntelligence:
    def __init__(self,database:str|Path,ledger:EventLedger,*,owner_id:str,owner_sessions=None):
        if not owner_id.strip():raise ValueError("owner_id is required")
        self.database=str(Path(database).resolve());self.ledger=ledger;self.owner_id=owner_id;self.owner_sessions=owner_sessions
        if owner_sessions is not None and hasattr(owner_sessions,"database") and Path(owner_sessions.database).resolve()!=Path(self.database).resolve():
            raise ValueError("ResearchIntelligence and OwnerSessionAuthority must share one database")
        if Path(ledger.database).resolve()!=Path(self.database).resolve():
            raise ValueError("ResearchIntelligence and EventLedger must share one database")
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS research_sources(
                source_id TEXT PRIMARY KEY,url TEXT NOT NULL,title TEXT NOT NULL,publisher TEXT NOT NULL,
                published_at TEXT,perspective_json TEXT NOT NULL,methodology_json TEXT NOT NULL,
                content_hash TEXT NOT NULL,source_group TEXT NOT NULL,registered_by TEXT NOT NULL,created_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS research_claims(
                claim_id TEXT PRIMARY KEY,statement TEXT NOT NULL,domain TEXT NOT NULL,
                created_by TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS claim_evidence(
                evidence_id TEXT PRIMARY KEY,claim_id TEXT NOT NULL,source_id TEXT NOT NULL,
                relation TEXT NOT NULL,excerpt_hash TEXT NOT NULL,locator TEXT NOT NULL,
                reviewer_id TEXT NOT NULL,review_status TEXT NOT NULL,created_at TEXT NOT NULL,
                UNIQUE(claim_id,source_id,locator))""")
            db.execute("""CREATE TABLE IF NOT EXISTS research_promotions(
                claim_id TEXT PRIMARY KEY,approved_by TEXT NOT NULL,reviewer_id TEXT NOT NULL,
                approved_at TEXT NOT NULL,knowledge_ref TEXT NOT NULL)""")

    def _authenticated_owner_id(self, db: sqlite3.Connection, owner_token: str) -> str:
        """Verify the persistent Owner session on the exact write connection."""
        if self.owner_sessions is None:
            raise PermissionError("Persistent OwnerSessionAuthority is required for authenticated research intake")
        identity = self.owner_sessions.verify(owner_token, _connection=db)
        owner_id = getattr(identity, "owner_id", None)
        if not isinstance(owner_id, str) or owner_id != self.owner_id:
            raise PermissionError("Authenticated session is not the configured ResearchIntelligence Owner")
        return owner_id

    def register_source_authenticated(self, *, source_id: str, url: str, title: str,
                                      publisher: str, content_hash: str, source_group: str,
                                      owner_token: str, perspective: dict | None = None,
                                      methodology: dict | None = None,
                                      published_at: str | None = None) -> dict:
        """Register a source only for the live Owner, atomically with its ledger event."""
        if not _ID.fullmatch(source_id) or not _ID.fullmatch(source_group):
            raise ValueError("Invalid source identity")
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or len(url) > 2048:
            raise ValueError("Only credential-free HTTPS source URLs are accepted")
        if any(not isinstance(value, str) or not value.strip() for value in (title, publisher)):
            raise ValueError("Source metadata is incomplete")
        if not re.fullmatch(r"[a-f0-9]{64}", content_hash):
            raise ValueError("content_hash must be SHA-256")
        perspective = perspective or {}
        methodology = methodology or {}
        if not isinstance(perspective, dict) or not isinstance(methodology, dict):
            raise ValueError("Perspective and methodology must be objects")
        if len(canonical_json(perspective)) > 3000 or len(canonical_json(methodology)) > 3000:
            raise ValueError("Source metadata too large")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner_id = self._authenticated_owner_id(db, owner_token)
            db.execute("INSERT INTO research_sources VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (source_id, url, title, publisher, published_at, canonical_json(perspective),
                 canonical_json(methodology), content_hash, source_group, owner_id, now))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner-session",
                domain="knowledge-source", event_type="research.source.registered",
                aggregate_id=source_id, correlation_id=source_id,
                payload={"publisher": publisher, "content_hash": content_hash,
                         "source_group": source_group, "perspective_fields": sorted(perspective),
                         "methodology_fields": sorted(methodology)})
        return self.get_source(source_id)

    def create_claim_authenticated(self, *, claim_id: str, statement: str,
                                    domain: str, owner_token: str) -> dict:
        """Create a claim for the live Owner, atomically with its ledger event."""
        if not _ID.fullmatch(claim_id) or any(not isinstance(value, str) or not value.strip()
                                               for value in (statement, domain)):
            raise ValueError("Invalid claim")
        if len(statement) > 4000:
            raise ValueError("Claim exceeds 4,000 characters")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner_id = self._authenticated_owner_id(db, owner_token)
            db.execute("INSERT INTO research_claims VALUES (?,?,?,?,?,?,?)",
                (claim_id, statement, domain, owner_id, "UNVERIFIED", now, now))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner-session",
                domain=domain, event_type="research.claim.created", aggregate_id=claim_id,
                correlation_id=claim_id,
                payload={"statement_hash": hashlib.sha256(statement.encode()).hexdigest(),
                         "status": "UNVERIFIED"})
        return self.get_claim(claim_id)

    def add_evidence_authenticated(self, *, evidence_id: str, claim_id: str, source_id: str,
                                   relation: str, excerpt: str, locator: str,
                                   owner_token: str) -> dict:
        """Submit evidence for the live Owner; caller-supplied actor IDs are not accepted."""
        if not _ID.fullmatch(evidence_id) or relation not in _REL:
            raise ValueError("Invalid evidence identity or relation")
        if (not isinstance(excerpt, str) or len(excerpt) > 5000 or not excerpt.strip()
                or not isinstance(locator, str) or len(locator) > 1000 or not locator.strip()):
            raise ValueError("Evidence excerpt or locator invalid")
        now = utc_now()
        digest = hashlib.sha256(excerpt.encode()).hexdigest()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner_id = self._authenticated_owner_id(db, owner_token)
            if db.execute("SELECT 1 FROM research_claims WHERE claim_id=?", (claim_id,)).fetchone() is None:
                raise KeyError(claim_id)
            if db.execute("SELECT 1 FROM research_sources WHERE source_id=?", (source_id,)).fetchone() is None:
                raise KeyError(source_id)
            db.execute("INSERT INTO claim_evidence VALUES (?,?,?,?,?,?,?,?,?)",
                (evidence_id, claim_id, source_id, relation, digest, locator, owner_id, "PENDING", now))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner-session",
                domain="knowledge-source", event_type="research.evidence.submitted",
                aggregate_id=evidence_id, correlation_id=claim_id,
                payload={"claim_id": claim_id, "source_id": source_id, "relation": relation,
                         "excerpt_hash": digest, "review_status": "PENDING"})
        return {"id": evidence_id, "claim_id": claim_id, "source_id": source_id,
                "relation": relation, "excerpt_hash": digest, "review_status": "PENDING"}

    def register_source(self,*,source_id:str,url:str,title:str,publisher:str,content_hash:str,
                        source_group:str,registered_by:str,perspective:dict|None=None,
                        methodology:dict|None=None,published_at:str|None=None)->dict:
        """Register a source; registered_by is caller attribution, not authentication."""
        if not _ID.fullmatch(source_id) or not _ID.fullmatch(source_group):raise ValueError("Invalid source identity")
        parsed=urlsplit(url)
        if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or len(url)>2048:
            raise ValueError("Only credential-free HTTPS source URLs are accepted")
        if any(not isinstance(x,str) or not x.strip() for x in (title,publisher,registered_by)):raise ValueError("Source metadata is incomplete")
        if not re.fullmatch(r"[a-f0-9]{64}",content_hash):raise ValueError("content_hash must be SHA-256")
        perspective=perspective or {};methodology=methodology or {}
        if not isinstance(perspective,dict) or not isinstance(methodology,dict):raise ValueError("Perspective and methodology must be objects")
        # Keep source characterization bounded and descriptive; never use it as a credibility score.
        if len(canonical_json(perspective))>3000 or len(canonical_json(methodology))>3000:raise ValueError("Source metadata too large")
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO research_sources VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (source_id,url,title,publisher,published_at,canonical_json(perspective),canonical_json(methodology),
                 content_hash,source_group,registered_by,now))
            self.ledger.append_in_transaction(db,actor_id=registered_by,actor_version="research-intake",domain="knowledge-source",
                event_type="research.source.registered",aggregate_id=source_id,correlation_id=source_id,
                payload={"publisher":publisher,"content_hash":content_hash,"source_group":source_group,
                         "perspective_fields":sorted(perspective),"methodology_fields":sorted(methodology)})
        return self.get_source(source_id)

    def get_source(self,source_id:str)->dict:
        with closing(sqlite3.connect(self.database)) as db, db:
            r=db.execute("SELECT source_id,url,title,publisher,published_at,perspective_json,methodology_json,content_hash,source_group,registered_by,created_at FROM research_sources WHERE source_id=?",(source_id,)).fetchone()
        if not r:raise KeyError(source_id)
        return {"id":r[0],"url":r[1],"title":r[2],"publisher":r[3],"published_at":r[4],
                "perspective":json.loads(r[5]),"methodology":json.loads(r[6]),"content_hash":r[7],
                "source_group":r[8],"registered_by":r[9],"created_at":r[10]}

    def create_claim(self,*,claim_id:str,statement:str,domain:str,created_by:str)->dict:
        """Create a claim; created_by is caller attribution, not a verified principal."""
        if not _ID.fullmatch(claim_id) or any(not isinstance(x,str) or not x.strip() for x in (statement,domain,created_by)):
            raise ValueError("Invalid claim")
        if len(statement)>4000:raise ValueError("Claim exceeds 4,000 characters")
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO research_claims VALUES (?,?,?,?,?,?,?)",
                (claim_id,statement,domain,created_by,"UNVERIFIED",now,now))
            self.ledger.append_in_transaction(db,actor_id=created_by,actor_version="research-intake",domain=domain,
                event_type="research.claim.created",aggregate_id=claim_id,correlation_id=claim_id,
                payload={"statement_hash":hashlib.sha256(statement.encode()).hexdigest(),"status":"UNVERIFIED"})
        return self.get_claim(claim_id)

    def add_evidence(self,*,evidence_id:str,claim_id:str,source_id:str,relation:str,
                     excerpt:str,locator:str,reviewer_id:str)->dict:
        """Submit evidence; reviewer_id is caller attribution, not reviewer authentication."""
        if not _ID.fullmatch(evidence_id) or relation not in _REL:raise ValueError("Invalid evidence identity or relation")
        if len(excerpt)>5000 or not excerpt.strip() or len(locator)>1000 or not locator.strip():raise ValueError("Evidence excerpt or locator invalid")
        now=utc_now();digest=hashlib.sha256(excerpt.encode()).hexdigest()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM research_claims WHERE claim_id=?",(claim_id,)).fetchone() is None:
                raise KeyError(claim_id)
            if db.execute("SELECT 1 FROM research_sources WHERE source_id=?",(source_id,)).fetchone() is None:
                raise KeyError(source_id)
            db.execute("INSERT INTO claim_evidence VALUES (?,?,?,?,?,?,?,?,?)",
                (evidence_id,claim_id,source_id,relation,digest,locator,reviewer_id,"PENDING",now))
            self.ledger.append_in_transaction(db,actor_id=reviewer_id,actor_version="research-review",domain="knowledge-source",
                event_type="research.evidence.submitted",aggregate_id=evidence_id,correlation_id=claim_id,
                payload={"claim_id":claim_id,"source_id":source_id,"relation":relation,"excerpt_hash":digest,
                         "review_status":"PENDING"})
        return {"id":evidence_id,"claim_id":claim_id,"source_id":source_id,"relation":relation,
                "excerpt_hash":digest,"review_status":"PENDING"}

    def review_evidence(self,*,evidence_id:str,reviewer_id:str,accept:bool)->dict:
        """Legacy review primitive; reviewer_id is not authenticated. Use the session facade."""
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            r=db.execute("SELECT claim_id,reviewer_id,review_status FROM claim_evidence WHERE evidence_id=?",(evidence_id,)).fetchone()
            if not r:raise KeyError(evidence_id)
            if reviewer_id==r[1]:raise PermissionError("Evidence submitter cannot review their own evidence")
            if r[2]!="PENDING":raise ValueError("Evidence is already reviewed")
            status="ACCEPTED" if accept is True else "REJECTED"
            db.execute("UPDATE claim_evidence SET review_status=? WHERE evidence_id=?",(status,evidence_id))
            self.ledger.append_in_transaction(db,actor_id=reviewer_id,actor_version="independent-review",domain="knowledge-source",
                event_type="research.evidence.reviewed",aggregate_id=evidence_id,correlation_id=r[0],
                payload={"review_status":status})
        return {"id":evidence_id,"claim_id":r[0],"review_status":status}

    def review_evidence_authenticated(self, *, evidence_id: str, reviewer_session: str,
                                       reviewer_authority=None, accept: bool) -> dict:
        """Review evidence using a live, claim-scoped Owner-granted reviewer session."""
        if not isinstance(accept, bool):
            raise ValueError("accept must be a boolean")
        authority = reviewer_authority or getattr(self, "reviewer_authority", None)
        verify_reviewer = getattr(authority, "verify_reviewer_in_transaction", None)
        if not callable(verify_reviewer):
            raise PermissionError("Transaction-bound research reviewer authority is unavailable")
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT claim_id,reviewer_id,review_status FROM claim_evidence WHERE evidence_id=?",
                (evidence_id,),
            ).fetchone()
            if row is None:
                raise KeyError(evidence_id)
            if row[2] != "PENDING":
                raise ValueError("Evidence is already reviewed")
            reviewer = verify_reviewer(
                reviewer_session, category="RESEARCH", scope=f"claim:{row[0]}", _connection=db
            )
            reviewer_id = getattr(reviewer, "reviewer_id", getattr(reviewer, "agent_id", None))
            if not isinstance(reviewer_id, str) or not reviewer_id.strip():
                raise PermissionError("Reviewer authority returned no canonical principal")
            if reviewer_id == row[1]:
                raise PermissionError("Evidence submitter cannot review their own evidence")
            status = "ACCEPTED" if accept else "REJECTED"
            db.execute("UPDATE claim_evidence SET review_status=? WHERE evidence_id=?",
                       (status, evidence_id))
            self.ledger.append_in_transaction(
                db, actor_id=reviewer_id, actor_version="reviewer-session", domain="knowledge-source",
                event_type="research.evidence.reviewed", aggregate_id=evidence_id,
                correlation_id=row[0],
                payload={"review_status": status, "review_authority": "transaction-bound"},
            )
        return {"id": evidence_id, "claim_id": row[0], "review_status": status,
                "reviewer_id": reviewer_id}

    def assess_claim(self,claim_id:str)->dict:
        """Deterministic rules assessment; not an authenticated reviewer decision."""
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            claim=db.execute("SELECT domain FROM research_claims WHERE claim_id=?",(claim_id,)).fetchone()
            if claim is None:raise KeyError(claim_id)
            rows=db.execute("""SELECT e.relation,s.source_group FROM claim_evidence e
                JOIN research_sources s ON s.source_id=e.source_id
                WHERE e.claim_id=? AND e.review_status='ACCEPTED'""",(claim_id,)).fetchall()
            support={g for rel,g in rows if rel=="SUPPORTS"};refute={g for rel,g in rows if rel=="REFUTES"}
            if len(support)>=2 and len(refute)>=2:status="CONTESTED"
            elif len(support)>=2 and not refute:status="CORROBORATED"
            elif len(refute)>=2 and not support:status="REFUTED"
            elif support or refute:status="MIXED_OR_INSUFFICIENT"
            else:status="UNVERIFIED"
            db.execute("UPDATE research_claims SET status=?,updated_at=? WHERE claim_id=?",(status,utc_now(),claim_id))
            self.ledger.append_in_transaction(db,actor_id="research-assessor",actor_version="rules-v1",domain=claim[0],
                event_type="research.claim.assessed",aggregate_id=claim_id,correlation_id=claim_id,
                payload={"status":status,"independent_support_groups":len(support),
                         "independent_refutation_groups":len(refute),"method":"two-independent-publisher-groups-v1"})
        return {"claim_id":claim_id,"status":status,"independent_support_groups":len(support),
                "independent_refutation_groups":len(refute),
                "warning":"Publisher-group diversity is a minimum screen, not proof of truth or factual completeness."}

    def promote_claim(self,*,claim_id:str,owner_id:str,independent_reviewer_id:str,knowledge_ref:str)->dict:
        """Legacy ID-based promotion; supplied IDs are not session authentication.

        Keep this trusted-internal only. External promotion must use the authenticated
        Owner + claim-scoped reviewer facade below.
        """
        if owner_id!=self.owner_id:raise PermissionError("Only Owner may promote research into institutional knowledge")
        if not knowledge_ref.strip() or owner_id==independent_reviewer_id:raise ValueError("An independent reviewer and knowledge reference are required")
        self.assess_claim(claim_id)
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT domain,status FROM research_claims WHERE claim_id=?",(claim_id,)).fetchone()
            if row is None:raise KeyError(claim_id)
            if row[1]!="CORROBORATED":raise PermissionError("Only corroborated claims can be considered for promotion")
            db.execute("INSERT INTO research_promotions VALUES (?,?,?, ?,?)",
                (claim_id,owner_id,independent_reviewer_id,now,knowledge_ref))
            self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner",domain="knowledge-source",
                event_type="research.claim.promoted",aggregate_id=claim_id,correlation_id=claim_id,
                payload={"knowledge_ref":knowledge_ref,"independent_reviewer_id":independent_reviewer_id})
        return {"claim_id":claim_id,"status":"PROMOTED_WITH_OWNER_APPROVAL","knowledge_ref":knowledge_ref}

    def promote_claim_authenticated(self, *, claim_id: str, owner_token: str,
                                    reviewer_session: str, reviewer_authority=None,
                                    knowledge_ref: str) -> dict:
        """Promote a corroborated claim with Owner and reviewer checks on one DB transaction.

        reviewer_authority must implement verify_reviewer_in_transaction(session_token,
        *, category, scope, _connection) and verify the live runtime session plus active
        Owner grant using the supplied connection. Legacy ID-based promotion remains a
        trusted internal primitive and is not an HTTP authorization boundary.
        """
        if self.owner_sessions is None:
            raise PermissionError("Persistent OwnerSessionAuthority is required")
        if not isinstance(knowledge_ref, str) or not knowledge_ref.strip() or len(knowledge_ref) > 500:
            raise ValueError("A bounded knowledge reference is required")
        reviewer_authority = reviewer_authority or getattr(self, "reviewer_authority", None)
        verify_reviewer = getattr(reviewer_authority, "verify_reviewer_in_transaction", None)
        if not callable(verify_reviewer):
            raise PermissionError("Transaction-bound qualified reviewer authority is unavailable")
        now = utc_now()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner = self.owner_sessions.verify(owner_token, _connection=db)
            owner_id = getattr(owner, "owner_id", None)
            if owner_id != self.owner_id:
                raise PermissionError("Authenticated session is not the configured ResearchIntelligence Owner")
            reviewer = verify_reviewer(
                reviewer_session, category="RESEARCH", scope=f"claim:{claim_id}", _connection=db
            )
            reviewer_id = getattr(reviewer, "reviewer_id", getattr(reviewer, "agent_id", None))
            if not isinstance(reviewer_id, str) or not reviewer_id.strip():
                raise PermissionError("Reviewer authority returned no canonical principal")
            if reviewer_id == owner_id:
                raise PermissionError("Owner cannot act as the independent reviewer")
            claim = db.execute(
                "SELECT domain,status FROM research_claims WHERE claim_id=?", (claim_id,)
            ).fetchone()
            if claim is None:
                raise KeyError(claim_id)
            if db.execute("SELECT 1 FROM research_promotions WHERE claim_id=?", (claim_id,)).fetchone():
                raise ValueError("Claim has already been promoted")
            rows = db.execute("""SELECT e.relation,e.reviewer_id,s.source_group
                FROM claim_evidence e JOIN research_sources s ON s.source_id=e.source_id
                WHERE e.claim_id=? AND e.review_status='ACCEPTED'""", (claim_id,)).fetchall()
            if any(row[1] == reviewer_id for row in rows):
                raise PermissionError("Independent reviewer participated in claim evidence submission")
            support = {group for relation, _, group in rows if relation == "SUPPORTS"}
            refute = {group for relation, _, group in rows if relation == "REFUTES"}
            if len(support) < 2 or refute:
                raise PermissionError("Claim is not currently eligible for corroborated promotion")
            db.execute("UPDATE research_claims SET status='CORROBORATED',updated_at=? WHERE claim_id=?",
                       (now, claim_id))
            self.ledger.append_in_transaction(
                db, actor_id="research-assessor", actor_version="rules-v1", domain=claim[0],
                event_type="research.claim.assessed", aggregate_id=claim_id, correlation_id=claim_id,
                payload={"status":"CORROBORATED","independent_support_groups":len(support),
                         "independent_refutation_groups":len(refute),
                         "method":"two-independent-publisher-groups-v1","during_promotion":True})
            db.execute("INSERT INTO research_promotions VALUES (?,?,?,?,?)",
                       (claim_id, owner_id, reviewer_id, now, knowledge_ref.strip()))
            self.ledger.append_in_transaction(
                db, actor_id=owner_id, actor_version="owner-session", domain="knowledge-source",
                event_type="research.claim.promoted", aggregate_id=claim_id, correlation_id=claim_id,
                payload={"knowledge_ref":knowledge_ref.strip(),"independent_reviewer_id":reviewer_id,
                         "promotion_authority":"transaction-bound-owner-and-reviewer"})
        return {"claim_id":claim_id,"status":"PROMOTED_WITH_OWNER_APPROVAL",
                "knowledge_ref":knowledge_ref.strip(),"independent_reviewer_id":reviewer_id}

    def get_claim(self,claim_id:str)->dict:
        with closing(sqlite3.connect(self.database)) as db, db:
            r=db.execute("SELECT claim_id,statement,domain,created_by,status,created_at,updated_at FROM research_claims WHERE claim_id=?",(claim_id,)).fetchone()
        if not r:raise KeyError(claim_id)
        return {"id":r[0],"statement":r[1],"domain":r[2],"created_by":r[3],"status":r[4],"created_at":r[5],"updated_at":r[6]}

    def summary_authenticated(self, *, owner_token: str)->dict:
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            if self.owner_sessions is None:
                from .owner_auth import verify_owner_token
                actor_id=verify_owner_token(owner_token)["actor_id"]
            else:
                actor_id=self.owner_sessions.verify(owner_token,_connection=db).owner_id
            if actor_id!=self.owner_id:
                raise PermissionError("Authenticated session is not the configured ResearchIntelligence Owner")
            sources=db.execute("SELECT COUNT(*) FROM research_sources").fetchone()[0]
            claims=db.execute("SELECT status,COUNT(*) FROM research_claims GROUP BY status").fetchall()
            pending=db.execute("SELECT COUNT(*) FROM claim_evidence WHERE review_status='PENDING'").fetchone()[0]
            promoted=db.execute("SELECT COUNT(*) FROM research_promotions").fetchone()[0]
        return {"sources":sources,"claims":sum(x[1] for x in claims),"claims_by_status":dict(claims),
                "evidence_pending_review":pending,"promoted_claims":promoted,
                "web_fetcher":"NOT_CONFIGURED","automatic_memory_ingestion":False}

    def summary(self)->dict:
        """Unauthenticated internal projection; external readers use summary_authenticated."""
        with closing(sqlite3.connect(self.database)) as db, db:
            sources=db.execute("SELECT COUNT(*) FROM research_sources").fetchone()[0]
            claims=db.execute("SELECT status,COUNT(*) FROM research_claims GROUP BY status").fetchall()
            pending=db.execute("SELECT COUNT(*) FROM claim_evidence WHERE review_status='PENDING'").fetchone()[0]
            promoted=db.execute("SELECT COUNT(*) FROM research_promotions").fetchone()[0]
        return {"sources":sources,"claims":sum(x[1] for x in claims),"claims_by_status":dict(claims),
                "evidence_pending_review":pending,"promoted_claims":promoted,
                "web_fetcher":"NOT_CONFIGURED","automatic_memory_ingestion":False}
