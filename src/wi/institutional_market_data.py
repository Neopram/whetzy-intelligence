"""W10.5 metadata-only AQIL market-data provenance catalog."""
import hashlib, json, re, sqlite3, uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from .aqil_authorization import canonical_authority_database, connect_aqil_authorized

class InstitutionalMarketDataError(ValueError): pass

class InstitutionalMarketDataCatalog:
    OWNER_ID = "FGT"
    USES = {"INTERNAL_RESEARCH", "DERIVED_ANALYSIS", "PUBLIC_DISPLAY", "REDISTRIBUTION", "COMMERCIAL_USE", "MODEL_TRAINING"}

    def __init__(self, database, *, owner_sessions, owner_id="FGT"):
        if owner_sessions is None or owner_id != self.OWNER_ID:
            raise ValueError("FGT Owner session authority is required")
        self.database = str(Path(database).resolve())
        self.owner_sessions = owner_sessions
        self.operational_database = canonical_authority_database(owner_sessions, fallback=self.database)
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS aqil_data_providers(
              provider_id TEXT PRIMARY KEY, provider_name TEXT NOT NULL, domain TEXT NOT NULL,
              license_type TEXT NOT NULL, territory TEXT NOT NULL, permitted_uses_json TEXT NOT NULL,
              rights_evidence_sha256 TEXT NOT NULL, rights_status TEXT NOT NULL CHECK(rights_status='OWNER_RECORDED_UNVERIFIED'),
              enabled INTEGER NOT NULL CHECK(enabled=0), created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS aqil_instruments(
              instrument_id TEXT PRIMARY KEY, asset_class TEXT NOT NULL, symbol TEXT NOT NULL,
              venue TEXT NOT NULL, currency TEXT NOT NULL, identifier_type TEXT NOT NULL,
              identifier_value TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS aqil_dataset_manifests(
              dataset_id TEXT PRIMARY KEY, instrument_id TEXT NOT NULL, provider_id TEXT NOT NULL,
              source_as_of TEXT NOT NULL, ingested_at TEXT NOT NULL, delay_seconds INTEGER NOT NULL,
              calendar_id TEXT NOT NULL, corporate_actions_status TEXT NOT NULL, quality_flags_json TEXT NOT NULL,
              revision_of TEXT, data_sha256 TEXT NOT NULL, retention_days INTEGER NOT NULL,
              rights_status TEXT NOT NULL CHECK(rights_status='OWNER_RECORDED_UNVERIFIED'),
              research_readiness TEXT NOT NULL CHECK(research_readiness='QUARANTINED_NOT_RESEARCH_READY'),
              created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS aqil_market_catalog_events(
              event_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL CHECK(actor_id='FGT'),
              event_type TEXT NOT NULL, subject_id TEXT NOT NULL, evidence_sha256 TEXT NOT NULL, occurred_at TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS aqil_providers_immutable_update BEFORE UPDATE ON aqil_data_providers
              BEGIN SELECT RAISE(ABORT,'AQIL providers are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS aqil_providers_immutable_delete BEFORE DELETE ON aqil_data_providers
              BEGIN SELECT RAISE(ABORT,'AQIL providers are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS aqil_instruments_immutable_update BEFORE UPDATE ON aqil_instruments
              BEGIN SELECT RAISE(ABORT,'AQIL instruments are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS aqil_instruments_immutable_delete BEFORE DELETE ON aqil_instruments
              BEGIN SELECT RAISE(ABORT,'AQIL instruments are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS aqil_datasets_immutable_update BEFORE UPDATE ON aqil_dataset_manifests
              BEGIN SELECT RAISE(ABORT,'AQIL datasets are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS aqil_datasets_immutable_delete BEFORE DELETE ON aqil_dataset_manifests
              BEGIN SELECT RAISE(ABORT,'AQIL datasets are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS aqil_catalog_events_immutable_update BEFORE UPDATE ON aqil_market_catalog_events
              BEGIN SELECT RAISE(ABORT,'AQIL catalog events are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS aqil_catalog_events_immutable_delete BEFORE DELETE ON aqil_market_catalog_events
              BEGIN SELECT RAISE(ABORT,'AQIL catalog events are immutable'); END;
            """)
    def _authorized_connection(self, *, write: bool) -> sqlite3.Connection:
        return connect_aqil_authorized(self.database, owner_sessions=self.owner_sessions, write=write)

    def _owner(self, token, *, _connection=None):
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("AQIL Owner authorization requires the active caller transaction")
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if getattr(identity, "owner_id", None) != self.OWNER_ID:
            raise PermissionError("Constitutional FGT Owner authorization required")

    @staticmethod
    def _text(value, field, limit=200):
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
            raise InstitutionalMarketDataError(field + " is required and bounded")
        return value.strip()

    @staticmethod
    def _sha(value, field):
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise InstitutionalMarketDataError(field + " must be lowercase SHA-256")
        return value

    @staticmethod
    def _time(value):
        if not isinstance(value, str) or len(value) > 64:
            raise InstitutionalMarketDataError("source_as_of must be timezone-aware ISO-8601")
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise InstitutionalMarketDataError("source_as_of must be timezone-aware ISO-8601") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise InstitutionalMarketDataError("source_as_of requires a timezone offset")
        return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

    def _event(self, db, kind, subject, digest, now):
        db.execute("INSERT INTO aqil_market_catalog_events VALUES(?,?,?,?,?,?)",
            (str(uuid.uuid4()), self.OWNER_ID, kind, subject, digest, now))

    def register_provider(self, *, owner_session, provider_name, domain, license_type, territory, permitted_uses, rights_evidence_sha256):
        name = self._text(provider_name, "provider_name")
        host = self._text(domain, "domain", 255).lower()
        if not re.fullmatch(r"[a-z0-9.-]+", host) or "." not in host:
            raise InstitutionalMarketDataError("domain must be a hostname, not a URL")
        license_name = self._text(license_type, "license_type")
        territory_name = self._text(territory, "territory", 120)
        if not isinstance(permitted_uses, list) or not permitted_uses or any(not isinstance(x, str) or x not in self.USES for x in permitted_uses):
            raise InstitutionalMarketDataError("permitted_uses must be a non-empty allowlisted list")
        if len(set(permitted_uses)) != len(permitted_uses):
            raise InstitutionalMarketDataError("permitted_uses must be unique")
        evidence = self._sha(rights_evidence_sha256, "rights_evidence_sha256")
        pid = "aqil-provider-" + uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        with closing(self._authorized_connection(write=True)) as db, db:
            self._owner(owner_session, _connection=db)
            db.execute("INSERT INTO aqil_data_providers VALUES(?,?,?,?,?,?,?,'OWNER_RECORDED_UNVERIFIED',0,?)",
                (pid, name, host, license_name, territory_name, json.dumps(sorted(permitted_uses)), evidence, now))
            self._event(db, "PROVIDER_RIGHTS_EVIDENCE_RECORDED", pid, evidence, now)
        return {"provider_id": pid, "rights_status": "OWNER_RECORDED_UNVERIFIED", "provider_enabled": False, "network_access": "DISABLED"}

    def register_instrument(self, *, owner_session, asset_class, symbol, venue, currency, identifier_type, identifier_value):
        asset = self._text(asset_class, "asset_class", 80).upper()
        sym = self._text(symbol, "symbol", 80).upper()
        venue_name = self._text(venue, "venue", 100).upper()
        curr = self._text(currency, "currency", 3).upper()
        if not re.fullmatch(r"[A-Z]{3}", curr):
            raise InstitutionalMarketDataError("currency must be a three-letter code")
        id_type = self._text(identifier_type, "identifier_type", 40).upper()
        id_value = self._text(identifier_value, "identifier_value", 120)
        iid = "aqil-instrument-" + uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        evidence = hashlib.sha256("|".join((asset, sym, venue_name, curr, id_type, id_value)).encode()).hexdigest()
        with closing(self._authorized_connection(write=True)) as db, db:
            self._owner(owner_session, _connection=db)
            db.execute("INSERT INTO aqil_instruments VALUES(?,?,?,?,?,?,?,?)", (iid, asset, sym, venue_name, curr, id_type, id_value, now))
            self._event(db, "INSTRUMENT_IDENTITY_RECORDED", iid, evidence, now)
        return {"instrument_id": iid, "status": "OWNER_RECORDED_UNVERIFIED", "market_data_connected": False}

    def register_dataset(self, *, owner_session, instrument_id, provider_id, source_as_of, delay_seconds, calendar_id,
                         corporate_actions_status, quality_flags, data_sha256, revision_of=None, retention_days=365):
        as_of = self._time(source_as_of)
        calendar = self._text(calendar_id, "calendar_id", 100)
        if isinstance(delay_seconds, bool) or not isinstance(delay_seconds, int) or not 0 <= delay_seconds <= 31536000:
            raise InstitutionalMarketDataError("delay_seconds must be bounded non-negative integer seconds")
        if corporate_actions_status not in {"COMPLETE", "PARTIAL", "NOT_AVAILABLE", "UNKNOWN"}:
            raise InstitutionalMarketDataError("Unsupported corporate_actions_status")
        if not isinstance(quality_flags, list) or len(quality_flags) > 50 or any(not isinstance(x, str) or not x.strip() or len(x) > 100 for x in quality_flags):
            raise InstitutionalMarketDataError("quality_flags must be a bounded list")
        digest = self._sha(data_sha256, "data_sha256")
        if revision_of is not None:
            revision_of = self._text(revision_of, "revision_of", 120)
        if isinstance(retention_days, bool) or not isinstance(retention_days, int) or not 1 <= retention_days <= 3650:
            raise InstitutionalMarketDataError("retention_days must be between 1 and 3650")
        did = "aqil-dataset-" + uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        with closing(self._authorized_connection(write=True)) as db, db:
            self._owner(owner_session, _connection=db)
            if db.execute("SELECT 1 FROM aqil_data_providers WHERE provider_id=?", (provider_id,)).fetchone() is None:
                raise InstitutionalMarketDataError("Provider must already exist in the catalog")
            if db.execute("SELECT 1 FROM aqil_instruments WHERE instrument_id=?", (instrument_id,)).fetchone() is None:
                raise InstitutionalMarketDataError("Instrument must already exist in the catalog")
            if revision_of is not None:
                prior = db.execute("SELECT instrument_id,provider_id FROM aqil_dataset_manifests WHERE dataset_id=?", (revision_of,)).fetchone()
                if prior is None or prior != (instrument_id, provider_id):
                    raise InstitutionalMarketDataError("revision_of must reference a prior manifest for the same instrument and provider")
            db.execute("INSERT INTO aqil_dataset_manifests VALUES(?,?,?,?,?,?,?,?,?,?,?,?, 'OWNER_RECORDED_UNVERIFIED','QUARANTINED_NOT_RESEARCH_READY',?)",
                (did, instrument_id, provider_id, as_of, now, delay_seconds, calendar, corporate_actions_status,
                 json.dumps(sorted(set(quality_flags))), revision_of, digest, retention_days, now))
            self._event(db, "DATASET_MANIFEST_RECORDED", did, digest, now)
        return {"dataset_id": did, "source_as_of": as_of, "ingested_at": now,
            "rights_status": "OWNER_RECORDED_UNVERIFIED", "research_readiness": "QUARANTINED_NOT_RESEARCH_READY",
            "data_payload_stored": False, "network_access": "DISABLED", "paid_provider_access": "DISABLED"}

    def snapshot(self, *, owner_session, limit=100):
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise InstitutionalMarketDataError("limit must be between 1 and 200")
        with closing(self._authorized_connection(write=False)) as db, db:
            self._owner(owner_session, _connection=db)
            db.row_factory = sqlite3.Row
            providers = [dict(x) for x in db.execute("SELECT provider_id,provider_name,domain,license_type,territory,permitted_uses_json,rights_status,enabled,created_at FROM aqil_data_providers ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()]
            instruments = [dict(x) for x in db.execute("SELECT instrument_id,asset_class,symbol,venue,currency,identifier_type,identifier_value,created_at FROM aqil_instruments ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()]
            datasets = [dict(x) for x in db.execute("SELECT dataset_id,instrument_id,provider_id,source_as_of,ingested_at,delay_seconds,calendar_id,corporate_actions_status,quality_flags_json,revision_of,data_sha256,retention_days,rights_status,research_readiness FROM aqil_dataset_manifests ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()]
        for p in providers: p["permitted_uses"] = json.loads(p.pop("permitted_uses_json"))
        for d in datasets: d["quality_flags"] = json.loads(d.pop("quality_flags_json"))
        return {"compartment": "WI_INSTITUTIONAL_RESEARCH", "read_only": True, "providers": providers,
            "instruments": instruments, "datasets": datasets, "network_access": "DISABLED",
            "paid_data_access": "DISABLED", "research_ready_datasets": 0, "rights_independently_verified": False}
