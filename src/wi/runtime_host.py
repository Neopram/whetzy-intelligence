"""Explicitly provisioned local runtime host; never auto-started by Mission Control."""
from __future__ import annotations
import errno,json,os,sqlite3,threading,signal,uuid,time
from pathlib import Path
from .ledger import EventLedger,utc_now
from .presence import PresenceService
from .missions import MissionStore
from .scheduler import TaskScheduler
from .mission_plan_dispatcher import MissionPlanDispatcher
from .policy import PolicyEngine
from .clearance import validate_clearance
from .model_gateway import ModelGateway,NoEligibleModel
from .runtime import AgentPrincipal,SessionAuthority,ArtifactStore,AgentRuntime,ToolDefinition,RuntimeDenied
from .providers import configured_model_adapters,TavilyResearchTool,ProviderUnavailable
from .profiles import ProfileStore
from .agent_memory import AgentMemoryIndex
from .skill_candidates import SkillCandidateRegistry
from .reflections import ReflectionJournal
from .evolution_evaluator import EvolutionEvaluator
from .promptops_governance import PromptOpsRegistry
from .promptops_git import TrustedGitInspectorError, TrustedGitRepositoryInspector
from .promptops_host import PromptOpsHostAdapter
from .promptops_evaluation import PromptOpsEvaluationRunner
from .career import CareerService
from .merit import MeritEngine
from .succession import SuccessionRegistry
from .academy import AcademyService
from .training import KnowledgeRegistry
from .model_probes import LocalOllamaProbe, OpenRouterPublicCatalogProbe, ModelEvidenceArchive
from .mailbox import AgentMailbox
from .owner_channel import OwnerChannel
from .governance import CouncilGovernance
from .service_authorization import build_service_authorizer
from .mailbox_worker import AgentMailboxWorker, AgentMailboxProcessingSupervisor
from .asset_registry import AssetRegistry
from .commercial_evidence import CommercialEvidenceLedger
from .commercial_service import CommercialEvidenceService
from .opportunity_registry import OpportunityRegistry
from .runtime_supervisor import RuntimeSupervisor
from .worker_supervisor import DurableWorkerHeartbeat, HeadquartersWorkerHeartbeat, WorkerSupervisor
from .schedule_registry import ScheduleRegistry, SchedulePoller
from .resource_budgets import ResourceBudgetLedger
from .reconciliation import ActionReconciler
from .context_registry import ContextRegistry
from .artifact_vault import EncryptedArtifactVault
from .read_only_pilot import ReadOnlyPilot
from .runtime_watchdog import RuntimeWatchdog
from .runtime_operations import RuntimeOperationsSupervisor
from .runtime_key_rotation import RuntimeKeyRotationCoordinator
from .venture import VentureFoundry
from .prototype_dossier import PrototypeDossierService
from .venture_asset_intake import VentureAssetIntake
from .asset_development import AssetDevelopmentEngine
from .asset_lifecycle import ProductLifecycle
from .asset_review import AssetReviewService
from .review_authorities import OwnerGrantedReviewerAuthority, RuntimeArtifactAuthorshipAuthority
from .institutional import InstitutionalGraph, InstitutionalGraphOwnerAccess, DecisionJournal
from .release_readiness import ReleaseReadinessService
from .commercial_catalog import CommercialCatalogService
from .commercial_orders import CommercialOrderService
from .channel_governance import ChannelGovernanceService
from .subscription_operations import SubscriptionOperations
from .customer_success import CustomerSuccessService
from .external_provider_registry import ExternalProviderRegistry
from .marketplace_job_contracts import MarketplaceJobContracts
from .marketplace_deliverable_assurance import MarketplaceDeliverableAssurance
from .agent_contribution_projection import AgentContributionProjection
from .contribution_integrity import ContributionIntegrityAnalyzer
from .agent_reward_simulator import AgentRewardSimulator
from .agent_economy_policies import AgentEconomyPolicyRegistry
from .accounting_policy_registry import AccountingPolicyRegistry
from .accounting_chart_templates import AccountingChartTemplateRegistry
from .accounting_controls import AccountingControlService
from .financial_operations_workspace import FinancialOperationsWorkspace
from .treasury_compartments import TreasuryCompartmentRegistry
from .cash_flow_forecast import CashFlowForecastService
from .tax_obligations import TaxObligationRegistry
from .accounting_period_close import AccountingPeriodCloseService
from .financial_recovery import FinancialRecoveryControlPlane
from .accounting_document_registry import AccountingDocumentRegistry
from .revenue_assurance import RevenueAssurance
from .accounting import DoubleEntryBook
from .commercial_reconciliation import CommercialSettlementReconciliation
from .commercial_workspace import CommercialOpportunityWorkspace
from .business_studio import BusinessStudioWorkspace
from .venture_studio import VentureStudioService
from .institutional_governance import InstitutionalGovernanceEngine
from .token_readiness import TokenReadinessRegistry
from .tokenomics_scenarios import TokenomicsScenarioEngine
from .token_contract_specs import TokenContractSpecRegistry
from .token_readiness_reviews import TokenReadinessReviewRegistry
from .token_participation import TokenParticipationRegistry
from .token_paper_market import TokenPaperMarketEngine
from .token_disclosures import TokenDisclosureRegistry
from .token_readiness_overview import TokenReadinessOverview
from .founder_wealth_boundary import FounderWealthBoundary
from .founder_portfolio_snapshots import FounderPortfolioSnapshotRegistry
from .founder_portfolio_reconciliation import FounderPortfolioReconciliationRegistry
from .founder_portfolio_risk import FounderPortfolioRiskAnalytics
from .institutional_market_data import InstitutionalMarketDataCatalog
from .aqil_experiment_registry import AQILExperimentRegistry
from .aqil_research_pipeline import AQILResearchPipeline
from .aqil_paper_portfolio import AQILPaperPortfolio
from .aqil_risk_governance import AQILRiskGovernance
from .executive_authority import ExecutiveAuthority
from .executive_telemetry import ExecutiveTelemetry
from .executive_alerts import ExecutiveAlertQueue
from .executive_briefing import ExecutiveBriefing
from .external_notifications import ExternalNotificationPolicy
from .runtime_administration import RuntimeAdministration
from .whetzy_gateway import WhetzyGovernanceGateway
from .whetzy_github_reader import GitHubRESTContentsClient, WhetzyGitHubReadAdapter
from contextlib import closing

class RuntimeHostUnavailable(RuntimeError):pass

class RuntimeHostLifecycle:
 """Explicit readiness state machine; it never starts workers or provider calls."""
 STATES={"PREPARED_NOT_STARTED","STARTING","READY","DEGRADED","STOPPING","STOPPED"}
 def __init__(self,*,database,ledger):
  self.database=str(database);self.ledger=ledger
  self.state="PREPARED_NOT_STARTED";self.started_at=None;self.stopped_at=None
  self.shutdown_event=threading.Event()
  # Shared admission lock linearizes shutdown requests against supervisor tick creation.
  self.shutdown_lock=threading.RLock()
  self.last_checks={"database":"NOT_CHECKED","ledger":"NOT_CHECKED"}
  self.process_session_id=uuid.uuid4().hex
  self.process_id=os.getpid()
  self.recovery_status="NOT_CHECKED"
  self.interrupted_sessions=[]
  self.worker_supervisors=[]
  self.managed_services=[]
  self.workers_drained=True
  self.active_ticks=0
  self.tick_condition=threading.Condition(self.shutdown_lock)
 def attach_worker_supervisor(self,worker):
  """Register a dormant or running worker before it can outlive host shutdown."""
  with self.shutdown_lock:
   if self.state!="READY" or self.shutdown_event.is_set():
    raise RuntimeHostUnavailable("Worker pools may be attached only to a ready host accepting work")
   if not callable(getattr(worker,"stop",None)) or not callable(getattr(worker,"wait_stopped",None)) or not callable(getattr(worker,"status",None)):
    raise RuntimeHostUnavailable("Worker supervisor must expose stop(), wait_stopped() and status()")
   state=worker.status().get("supervisor")
   if state not in {"READY_NOT_STARTED","RUNNING","STOPPING"}:
    raise RuntimeHostUnavailable("Worker supervisor is not in an attachable state")
   if worker not in self.worker_supervisors:self.worker_supervisors.append(worker)
   self.workers_drained=False
   return {"attached":True,"worker_supervisors":len(self.worker_supervisors)}
 def attach_managed_service(self,service):
  """Register a managed service before start so host shutdown owns its full lifecycle."""
  with self.shutdown_lock:
   if self.state!="READY" or self.shutdown_event.is_set():
    raise RuntimeHostUnavailable("Managed services may be attached only to a ready host accepting work")
   if not callable(getattr(service,"start",None)) or not callable(getattr(service,"stop",None)) or not callable(getattr(service,"wait_stopped",None)) or not callable(getattr(service,"status",None)):
    raise RuntimeHostUnavailable("Managed service must expose start(), stop(), wait_stopped() and status()")
   if service in self.managed_services:raise RuntimeHostUnavailable("Managed service is already attached")
   self.managed_services.append(service)
   return {"attached":True,"managed_services":len(self.managed_services)}
 def begin_tick(self):
  """Admit one synchronous task tick only while READY; shutdown closes admission."""
  with self.shutdown_lock:
   if self.state!="READY" or self.shutdown_event.is_set():
    raise RuntimeHostUnavailable("Runtime lifecycle is not accepting task ticks")
   self.active_ticks+=1
   return {"admitted":True,"active_ticks":self.active_ticks}
 def end_tick(self):
  """Release a previously admitted tick and wake a waiting shutdown."""
  with self.shutdown_lock:
   if self.active_ticks<=0:raise RuntimeHostUnavailable("Runtime tick admission counter underflow")
   self.active_ticks-=1
   self.tick_condition.notify_all()
   return {"active_ticks":self.active_ticks}
 def wait_for_ticks(self,*,timeout_seconds):
  if isinstance(timeout_seconds,bool) or not isinstance(timeout_seconds,(int,float)) or not 0<=timeout_seconds<=300:
   raise ValueError("timeout_seconds must be between 0 and 300")
  deadline=time.monotonic()+timeout_seconds
  with self.tick_condition:
   while self.active_ticks:
    remaining=deadline-time.monotonic()
    if remaining<=0:return False
    self.tick_condition.wait(remaining)
   return True
 def _open_process_session(self):
  """Atomically detect abandoned host sessions and register this process; never replay work."""
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   # Persist the schema independently so an audit failure rolls back only the
   # process registration, not the table needed to inspect the failed startup.
   db.execute("""CREATE TABLE IF NOT EXISTS runtime_host_sessions(
    session_id TEXT PRIMARY KEY,status TEXT NOT NULL,started_at TEXT NOT NULL,
    stopped_at TEXT,interrupted_by TEXT,process_id INTEGER)""")
   db.execute("BEGIN IMMEDIATE")
   columns={row[1] for row in db.execute("PRAGMA table_info(runtime_host_sessions)")}
   if "process_id" not in columns:db.execute("ALTER TABLE runtime_host_sessions ADD COLUMN process_id INTEGER")
   required={"session_id","status","started_at","stopped_at","interrupted_by","process_id"}
   actual={row[1] for row in db.execute("PRAGMA table_info(runtime_host_sessions)")}
   missing=required-actual
   if missing:raise RuntimeError("Legacy runtime_host_sessions schema is missing required columns: "+", ".join(sorted(missing)))
   rows=db.execute("SELECT session_id,process_id FROM runtime_host_sessions WHERE status='RUNNING' ORDER BY started_at").fetchall()
   active=[row[0] for row in rows if row[1] is not None and self._process_is_alive(row[1])]
   if active:
    raise RuntimeHostUnavailable("Another WI runtime host process is already active; refusing duplicate startup")
   interrupted=[row[0] for row in rows]
   if interrupted:
    db.execute("""UPDATE runtime_host_sessions SET status='INTERRUPTED',
     stopped_at=?,interrupted_by=? WHERE status='RUNNING'""",(utc_now(),self.process_session_id))
   started=utc_now()
   db.execute("INSERT INTO runtime_host_sessions(session_id,status,started_at,process_id) VALUES(?,?,?,?)",
    (self.process_session_id,"RUNNING",started,self.process_id))
   if interrupted:
    self.ledger.append_in_transaction(db,actor_id="wi-runtime-host",actor_version="runtime-host",
     domain="operations",event_type="runtime.host.previous_process_interrupted",
     aggregate_id=self.process_session_id,correlation_id=self.process_session_id,
     payload={"new_session_id":self.process_session_id,"interrupted_session_ids":interrupted,
      "automatic_recovery":False,"automatic_replay":False,"owner_reconciliation_required":True})
   self.ledger.append_in_transaction(db,actor_id="wi-runtime-host",actor_version="runtime-host",
    domain="operations",event_type="runtime.host.process_started",
    aggregate_id=self.process_session_id,correlation_id=self.process_session_id,
    payload={"session_id":self.process_session_id,"interrupted_sessions":len(interrupted),
     "automatic_replay":False})
  self.interrupted_sessions=interrupted
  self.recovery_status="INTERRUPTED_SESSIONS_DETECTED" if interrupted else "CLEAN_START"
  return started
 def _process_is_alive(self,pid):
  try:
   os.kill(int(pid),0)
   return True
  except ProcessLookupError:
   return False
  except PermissionError:
   return True
  except OSError as exc:
   # Unknown OS errors are treated as alive: fail closed rather than steal a live lease.
   return getattr(exc,"errno",None)!=errno.ESRCH
 def _close_process_session(self):
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   changed=db.execute("""UPDATE runtime_host_sessions SET status='STOPPED',stopped_at=?
    WHERE session_id=? AND status='RUNNING'""",(utc_now(),self.process_session_id)).rowcount
   if changed:
    self.ledger.append_in_transaction(db,actor_id="wi-runtime-host",actor_version="runtime-host",
     domain="operations",event_type="runtime.host.process_stopped",
     aggregate_id=self.process_session_id,correlation_id=self.process_session_id,
     payload={"session_id":self.process_session_id,"automatic_replay":False})
 def start(self):
  if self.shutdown_event.is_set():
   raise RuntimeHostUnavailable("Host shutdown was requested; this lifecycle instance cannot restart")
  if self.state=="READY":return self.status()
  if self.state!="PREPARED_NOT_STARTED":
   raise RuntimeHostUnavailable("Host lifecycle cannot start from its current state")
  self.state="STARTING";self.started_at=utc_now()
  try:
   with closing(sqlite3.connect(self.database,timeout=5)) as db, db:
    db.execute("SELECT 1").fetchone()
   self.last_checks["database"]="PASS"
   valid,bad_event=self.ledger.verify_chain()
   if not valid:
    self.last_checks["ledger"]="FAIL"
    self.state="DEGRADED"
    raise RuntimeHostUnavailable(f"Event ledger integrity check failed at event {bad_event}")
   self.last_checks["ledger"]="PASS"
   with self.shutdown_lock:
    if self.shutdown_event.is_set():
     self.state="STOPPED";self.stopped_at=utc_now()
     raise RuntimeHostUnavailable("Host shutdown was requested during startup")
    self.started_at=self._open_process_session()
    self.state="READY"
  except Exception:
   if self.state=="STARTING":self.state="DEGRADED"
   raise
  return self.status()
 def request_shutdown(self):
  """Signal shutdown, serialized against admission of a new supervisor tick."""
  with self.shutdown_lock:
   self.shutdown_event.set()
   return self.status()
 def liveness(self):
  return {"live":self.state in {"STARTING","READY","DEGRADED","STOPPING"},"state":self.state}
 def readiness(self):
  return {"ready":self.state=="READY","state":self.state,"checks":dict(self.last_checks)}
 def status(self):
  return {"state":self.state,"live":self.liveness()["live"],
   "ready":self.readiness()["ready"],"started_at":self.started_at,
   "stopped_at":self.stopped_at,"checks":dict(self.last_checks),
   "workers_started":False,"providers_called":False,
   "shutdown_requested":self.shutdown_event.is_set(),
   "process_session_id":self.process_session_id,"recovery_status":self.recovery_status,
   "interrupted_sessions":list(self.interrupted_sessions),"automatic_replay":False,
   "worker_supervisors":len(self.worker_supervisors),"managed_services":len(self.managed_services),"active_ticks":self.active_ticks,"workers_drained":self.workers_drained}
 def shutdown(self,*,timeout_seconds=30.0):
  if isinstance(timeout_seconds,bool) or not isinstance(timeout_seconds,(int,float)) or not 0<=timeout_seconds<=300:
   raise ValueError("timeout_seconds must be between 0 and 300")
  self.request_shutdown()
  if self.state=="STOPPED":return self.status()
  if self.state=="PREPARED_NOT_STARTED":
   self.state="STOPPED";self.stopped_at=utc_now();return self.status()
  if self.state not in {"READY","DEGRADED","STOPPING"}:
   raise RuntimeHostUnavailable("Host lifecycle cannot shut down from its current state")
  self.state="STOPPING"
  deadline=time.monotonic()+timeout_seconds
  drained=self.wait_for_ticks(timeout_seconds=max(0.0,deadline-time.monotonic()))
  if not drained:
   self.workers_drained=False
   return self.status()
  for service in self.managed_services:
   service.stop()
  for worker in self.worker_supervisors:
   worker.stop()
  for service in self.managed_services:
   remaining=max(0.0,deadline-time.monotonic())
   if not service.wait_stopped(timeout_seconds=remaining):drained=False
  for worker in self.worker_supervisors:
   remaining=max(0.0,deadline-time.monotonic())
   if not worker.wait_stopped(timeout_seconds=remaining):drained=False
  self.workers_drained=drained
  if not drained:return self.status()
  self._close_process_session()
  self.state="STOPPED";self.stopped_at=utc_now()
  return self.status()


class RuntimeHostSignalBridge:
 """Opt-in SIGINT/SIGTERM bridge; never installed by runtime construction."""
 def __init__(self,lifecycle):
  self.lifecycle=lifecycle;self._previous={}
 def install(self):
  if threading.current_thread() is not threading.main_thread():
   raise RuntimeHostUnavailable("OS signal handlers must be installed from the main thread")
  if self._previous:return False
  installed={}
  try:
   for signum in (signal.SIGINT,signal.SIGTERM):
    installed[signum]=signal.signal(signum,self._handle)
  except Exception:
   for signum,previous in installed.items():signal.signal(signum,previous)
   raise
  self._previous=installed
  return True
 def _handle(self,signum,frame):
  # Signal handlers must not wait on a lock or perform lifecycle I/O.
  self.lifecycle.shutdown_event.set()
 def restore(self):
  if not self._previous:return False
  if threading.current_thread() is not threading.main_thread():
   raise RuntimeHostUnavailable("OS signal handlers must be restored from the main thread")
  previous=self._previous
  self._previous={}
  for signum,handler in previous.items():signal.signal(signum,handler)
  return True

def whetzy_owner_authority_ready(owner_sessions):
 """Whetzy grant administration requires the canonical authenticated FGT identity."""
 return owner_sessions is not None and getattr(owner_sessions,"owner_id",None)=="FGT"

def load_whetzy_github_app_token_provider(*,root,config_path=None,vault_path=None):
 """Load a configured Windows DPAPI GitHub App provider without performing network I/O.

 Loading is explicit: callers must opt in and the config must be enabled/READY_TO_CONNECT.
 A disabled or missing profile returns None; malformed or unsafe enabled profiles fail closed.
 """
 config_file=Path(config_path) if config_path is not None else Path(root)/"config"/"whetzy_github_app.json"
 if not config_file.is_file():
  return None
 try:
  config=json.loads(config_file.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as exc:
  raise RuntimeHostUnavailable("Whetzy GitHub App configuration is unreadable") from exc
 if not isinstance(config,dict):
  raise RuntimeHostUnavailable("Whetzy GitHub App configuration must be an object")
 if config.get("enabled") is not True:
  return None
 if config.get("status")!="READY_TO_CONNECT":
  raise RuntimeHostUnavailable("Whetzy GitHub App must be explicitly marked READY_TO_CONNECT")
 if config.get("provider")!="github_app_installation" or config.get("repository")!="Neopram/whetzy":
  raise RuntimeHostUnavailable("Whetzy GitHub App profile must target the exact approved repository")
 app_client_id=config.get("app_client_id")
 installation_id=config.get("installation_id")
 secret_id=config.get("private_key_secret_id")
 token_request=config.get("token_request")
 if not isinstance(app_client_id,str) or not app_client_id.strip():
  raise RuntimeHostUnavailable("GitHub App client ID is missing")
 if isinstance(installation_id,bool) or not isinstance(installation_id,int) or installation_id<=0:
  raise RuntimeHostUnavailable("GitHub App installation ID is missing")
 if len(app_client_id)>128 or any(ch.isspace() for ch in app_client_id):
  raise RuntimeHostUnavailable("GitHub App client ID is malformed")
 if secret_id!="whetzy-github-app-private-key":
  raise RuntimeHostUnavailable("GitHub App private-key secret reference is not the approved vault entry")
 expected_request={
  "endpoint":"POST https://api.github.com/app/installations/{installation_id}/access_tokens",
  "api_version":"2026-03-10",
  "repositories":["whetzy"],
  "permissions":{"contents":"read","metadata":"read"},
  "maximum_lifetime_seconds":3600,
  "expiry_tolerance_seconds":120,
  "cache_in_memory_only":True,
  "redirects":"DENY",
 }
 if not isinstance(token_request,dict) or token_request!=expected_request:
  raise RuntimeHostUnavailable("GitHub App token request differs from the exact one-repository read-only contract")
 if os.name!="nt":
  raise RuntimeHostUnavailable("The current-user DPAPI GitHub App vault is available only on Windows")
 vault_config=config.get("credential_vault")
 if (
  not isinstance(vault_config,dict)
  or vault_config.get("implementation")!="WindowsDPAPICredentialVault"
  or vault_config.get("protection")!="Windows DPAPI current-user"
  or vault_config.get("secret_material_in_repository") is not False
 ):
  raise RuntimeHostUnavailable("A current-user, repository-external Windows DPAPI credential vault is required")
 if vault_path is None:
  configured_path=vault_config.get("default_path")
  if not isinstance(configured_path,str) or not configured_path.strip():
   raise RuntimeHostUnavailable("GitHub App credential vault path is missing")
  configured_path=os.path.expandvars(configured_path)
  if "%" in configured_path:
   raise RuntimeHostUnavailable("GitHub App credential vault environment path did not resolve")
  vault_file=Path(configured_path).expanduser()
 else:
  vault_file=Path(vault_path).expanduser()
 if not vault_file.is_absolute():
  raise RuntimeHostUnavailable("GitHub App credential vault path must be absolute")
 resolved_vault=vault_file.resolve()
 try:
  resolved_vault.relative_to(Path(root).resolve())
 except ValueError:
  pass
 else:
  raise RuntimeHostUnavailable("GitHub App credential vault must remain outside the WI repository")
 try:
  from .windows_dpapi import WindowsDPAPICredentialVault
  from .whetzy_github_reader import GitHubAppInstallationTokenProvider
  vault=WindowsDPAPICredentialVault(vault_file)
  return GitHubAppInstallationTokenProvider(
   secret_manager=vault,app_client_id=app_client_id.strip(),
   installation_id=installation_id,private_key_secret_id=secret_id)
 except (TypeError,ValueError,OSError,RuntimeError) as exc:
  raise RuntimeHostUnavailable("Could not configure the DPAPI-backed GitHub App token provider") from exc

def resolve_whetzy_github_client(*, existing_client=None, token_provider=None):
 """Resolve one explicitly supplied Whetzy read client without performing network I/O."""
 if existing_client is not None and token_provider is not None:
  raise RuntimeHostUnavailable("Supply either a Whetzy GitHub client or token provider, not both")
 if token_provider is None:
  return existing_client
 try:
  return GitHubRESTContentsClient(token_provider=token_provider)
 except (TypeError, ValueError) as exc:
  raise RuntimeHostUnavailable("Whetzy GitHub token provider is invalid") from exc

def validate_runtime_owner_identity(*,owner_sessions,configured_owner_id):
 """Fail closed unless all runtime administration shares canonical FGT identity."""
 if configured_owner_id!="FGT":
  raise RuntimeHostUnavailable("WI_OWNER_ID must be the canonical Founder identity FGT")
 if owner_sessions is not None and getattr(owner_sessions,"owner_id",None)!=configured_owner_id:
  raise RuntimeHostUnavailable("Owner session authority identity does not match canonical WI_OWNER_ID")
 return configured_owner_id

def load_runtime_session_secret(secret_manager_adapter=None):
 """Load signing material from an injected OS/secret manager or the explicit env fallback."""
 if secret_manager_adapter is not None:
  reader=getattr(secret_manager_adapter,"get_active_secret",None)
  if not callable(reader):
   raise RuntimeHostUnavailable("Injected secret manager must expose get_active_secret()")
  value=reader()
  if not isinstance(value,bytes) or len(value)<32:
   raise RuntimeHostUnavailable("Secret manager returned an invalid active runtime key")
  return value
 secret=os.environ.get("WI_RUNTIME_SESSION_SECRET","")
 if len(secret)<64:
  raise RuntimeHostUnavailable("WI_RUNTIME_SESSION_SECRET must be a random 64-character hex secret")
 try:secret_bytes=bytes.fromhex(secret)
 except ValueError:raise RuntimeHostUnavailable("WI_RUNTIME_SESSION_SECRET must be hexadecimal") from None
 if len(secret_bytes)<32:
  raise RuntimeHostUnavailable("Runtime session secret must contain at least 32 random bytes")
 return secret_bytes

def validate_runtime_catalog_grants(*,departments,skills,known_departments,known_skills):
 """Reject manifest grants that are absent from the versioned institutional catalogs."""
 if not isinstance(departments,list) or not departments or len(departments)>10:
  raise RuntimeHostUnavailable("Principal needs 1–10 department grants")
 if not isinstance(skills,list) or not skills or len(skills)>100:
  raise RuntimeHostUnavailable("Principal needs 1–100 skill grants")
 if any(not isinstance(x,str) or not x.strip() for x in departments+skills):
  raise RuntimeHostUnavailable("Department and skill grants must be non-empty strings")
 if len(set(departments))!=len(departments) or len(set(skills))!=len(skills):
  raise RuntimeHostUnavailable("Duplicate department or skill grants are prohibited")
 unknown_departments=set(departments)-set(known_departments)
 unknown_skills=set(skills)-set(known_skills)
 if unknown_departments:
  raise RuntimeHostUnavailable("Principal references an unknown department")
 if unknown_skills:
  raise RuntimeHostUnavailable("Principal references an unknown skill")
 return tuple(departments),tuple(skills)

def project_runtime_host_public_status(host):
 """Return an allowlisted, serialization-safe runtime status DTO.

 Never expose the trusted composition registry itself: it contains live
 authority objects, bearer tokens and a session issuer.
 """
 if not isinstance(host,dict):
  raise TypeError("Runtime host registry must be a mapping")
 status=host.get("status")
 if status not in {"PREPARED_NOT_STARTED","STARTING","READY","DEGRADED","STOPPING","STOPPED"}:
  raise RuntimeHostUnavailable("Runtime host status is unknown")
 boolean_fields=("agent_execution_ready","worker_execution_ready","provider_execution_ready",
  "headquarters_presence_ready")
 result={"schema_version":"1.0.0","status":status}
 for field in boolean_fields:
  value=host.get(field)
  if type(value) is not bool:
   raise RuntimeHostUnavailable(f"Runtime host readiness field {field} is not boolean")
  result[field]=value
 return result


def build_runtime_host(*,root:str|Path,database:str|Path,owner_sessions=None,whetzy_github_client=None,whetzy_github_token_provider=None,whetzy_github_app_opt_in=False,whetzy_github_app_config_path=None,whetzy_github_credential_vault_path=None,artifact_encryption_provider=None,secret_manager_adapter=None,process_manager_adapter=None):
 if not isinstance(whetzy_github_app_opt_in,bool):
  raise RuntimeHostUnavailable("Whetzy GitHub App opt-in must be boolean")
 if whetzy_github_app_opt_in:
  if whetzy_github_client is not None or whetzy_github_token_provider is not None:
   raise RuntimeHostUnavailable("Do not mix GitHub App profile loading with an injected Whetzy client/provider")
  whetzy_github_token_provider=load_whetzy_github_app_token_provider(
   root=root,config_path=whetzy_github_app_config_path,vault_path=whetzy_github_credential_vault_path)
  if whetzy_github_token_provider is None:
   raise RuntimeHostUnavailable("Whetzy GitHub App is disabled or not configured")
 whetzy_github_client=resolve_whetzy_github_client(existing_client=whetzy_github_client,token_provider=whetzy_github_token_provider)
 root=Path(root);database=Path(database).resolve()
 secret_bytes=load_runtime_session_secret(secret_manager_adapter)
 manifest=json.loads((root/"config"/"runtime_principals.json").read_text(encoding="utf-8"))
 entries=manifest.get("principals",[])
 if not isinstance(entries,list):raise RuntimeHostUnavailable("Runtime principals manifest must contain a list")
 if not any(isinstance(item,dict) and item.get("enabled") is True for item in entries):
  raise RuntimeHostUnavailable("Runtime host requires at least one explicitly enabled principal")
 department_catalog=json.loads((root/"config"/"departments.json").read_text(encoding="utf-8"))
 department_entries=department_catalog.get("departments",[])
 known_departments={item["id"] for item in department_entries}
 department_compartments={item["id"]:item.get("compartment") for item in department_entries}
 if set(department_compartments)!=known_departments or any(not isinstance(v,str) or not v.strip() for v in department_compartments.values()):
  raise RuntimeHostUnavailable("Every runtime department must map to an explicit security compartment")
 skill_catalog=json.loads((root/"config"/"skill_taxonomy.json").read_text(encoding="utf-8"))
 known_skills={skill for domain in skill_catalog.get("domains",[]) for skill in domain.get("skills",[])}
 ledger=EventLedger(database);profile_store=ProfileStore(database,ledger,owner_sessions=owner_sessions)
 knowledge_registry=KnowledgeRegistry(database,ledger);career_service=CareerService(ledger)
 merit_engine=MeritEngine(ledger,root/"config"/"merit_rubric.json");principals=[]
 with closing(sqlite3.connect(database)) as db, db:
  profiles={r[0]:(r[1],r[2]) for r in db.execute("SELECT p.agent_id,p.department,p.runtime_version FROM agent_profiles p JOIN (SELECT agent_id,MAX(profile_version) AS v FROM agent_profiles GROUP BY agent_id) latest ON latest.agent_id=p.agent_id AND latest.v=p.profile_version")}
  for item in entries:
   if item.get("enabled") is not True:continue
   agent=item.get("agent_id");version=item.get("runtime_version")
   departments,skills=validate_runtime_catalog_grants(
    departments=item.get("departments",[]),skills=item.get("skills",[]),
    known_departments=known_departments,known_skills=known_skills)
   if not isinstance(agent,str) or not agent.strip() or agent not in profiles or not isinstance(version,str) or not version.strip() or version=="unassigned":
    raise RuntimeHostUnavailable("Runtime principal must match a registered profile and assigned runtime version")
   if profiles[agent][0] not in departments or profiles[agent][1]!=version:
    raise RuntimeHostUnavailable("Principal department/runtime version does not match the registered profile")
   if not isinstance(item.get("owner_approval_ref"),str) or not item["owner_approval_ref"].strip():
    raise RuntimeHostUnavailable("Each enabled principal requires an Owner approval reference")
   try:
    clearance_level,compartments=validate_clearance(item.get("clearance_level"),item.get("compartments",[]))
   except (TypeError,ValueError,PermissionError) as exc:
    raise RuntimeHostUnavailable("Runtime principal requires an Owner-approved C0-C4 clearance and explicit compartments: "+str(exc)) from exc
   for skill in skills:
    assessment=db.execute("""SELECT score,sample_size,evaluator_id,runtime_version FROM skill_assessments
      WHERE learner_id=? AND skill_id=? ORDER BY created_at DESC,assessment_id DESC LIMIT 1""",(agent,skill)).fetchone()
    if (not assessment or assessment[0]<0.8 or assessment[1]<3 or assessment[2]==agent or
        assessment[3]!=version):
     raise RuntimeHostUnavailable("Every runtime skill needs an independent assessment >=0.8, sample size >=3 and a matching runtime version")
   principals.append(AgentPrincipal(agent,version,tuple(departments),tuple(skills),True,clearance_level,compartments))
 agent_execution_ready=bool(principals)
 adapters=configured_model_adapters(str(root/"config"/"model_catalog.json"))
 provider_execution_ready=bool(adapters)
 agent_execution_ready=agent_execution_ready and provider_execution_ready
 owner_id=os.environ.get("WI_OWNER_ID","FGT")
 validate_runtime_owner_identity(owner_sessions=owner_sessions,configured_owner_id=owner_id)
 succession_registry=SuccessionRegistry(database,ledger,owner_id=owner_id)
 missions=MissionStore(database,ledger,owner_id=owner_id)
 scheduler=TaskScheduler(database,ledger,missions,owner_id=owner_id)
 plan_dispatcher=MissionPlanDispatcher(database=str(database),ledger=ledger,owner_id=owner_id,
  principals=principals,department_compartments=department_compartments,
  knowledge_registry=knowledge_registry)
 policy=PolicyEngine(database,owner_id=owner_id,owner_sessions=owner_sessions,ledger=ledger)
 tools={}
 try:
  research_catalog=json.loads((root/"config"/"research_provider_catalog.json").read_text(encoding="utf-8"))
  tavily_enabled=any(x.get("provider")=="Tavily Search" and x.get("status")=="ENABLED" for x in research_catalog.get("providers",[]))
  if tavily_enabled:
   search=TavilyResearchTool(daily_request_limit=30)
   tools["public-web-research"]=ToolDefinition("public_web_research","search","R1","KNOWLEDGE-SOURCE",search)
 except (ProviderUnavailable,OSError,json.JSONDecodeError):pass
 sessions=SessionAuthority(secret_bytes,principals,database=database)
 service_authorizer=build_service_authorizer(owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id,database=str(database))
 owner_channel=OwnerChannel(database,ledger,owner_id=owner_id,authorize=service_authorizer)
 council_governance=CouncilGovernance(database,ledger,owner_id=owner_id,authorize=service_authorizer)
 # Task acceptance must resolve the reviewer from this live runtime authority.
 scheduler.runtime_sessions=sessions
 contribution_projection=(AgentContributionProjection(ledger=ledger,owner_sessions=owner_sessions,agent_ids=[p.agent_id for p in principals],owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 economy_policy_registry=(AgentEconomyPolicyRegistry(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 accounting_policy_registry=(AccountingPolicyRegistry(database,owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 reward_simulator=(AgentRewardSimulator(projection=contribution_projection,policy_registry=economy_policy_registry)
  if contribution_projection is not None and economy_policy_registry is not None else None)
 contribution_integrity=(ContributionIntegrityAnalyzer(ledger=ledger,owner_sessions=owner_sessions,agent_ids=[p.agent_id for p in principals],owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 profile_store.runtime_sessions=sessions
 key_rotation=RuntimeKeyRotationCoordinator(database=database,ledger=ledger,owner_sessions=owner_sessions,
  runtime_sessions=sessions,owner_id=owner_id,secret_manager=secret_manager_adapter,
  process_manager=process_manager_adapter)
 runtime_administration=(RuntimeAdministration(owner_sessions=owner_sessions,
  runtime_sessions=sessions,ledger=ledger,owner_id=owner_id)
  if owner_sessions is not None else None)
 whetzy_governance_gateway=(WhetzyGovernanceGateway(database,owner_sessions=owner_sessions,
  runtime_sessions=sessions,ledger=ledger,owner_id="FGT")
  if whetzy_owner_authority_ready(owner_sessions) else None)
 whetzy_github_reader=(WhetzyGitHubReadAdapter(gateway=whetzy_governance_gateway,client=whetzy_github_client)
  if whetzy_governance_gateway is not None and whetzy_github_client is not None else None)
 institutional_governance=(InstitutionalGovernanceEngine(database,ledger,
  chamber_config=root/"config"/"chamber_governance.json",
  agent_config=root/"config"/"agents.json",owner_sessions=owner_sessions,
  runtime_sessions=sessions,owner_id=owner_id) if owner_sessions is not None else None)
 executive_authority=(ExecutiveAuthority(database,owner_sessions=owner_sessions,
  ledger=ledger,owner_id=owner_id) if owner_sessions is not None and owner_id=="FGT" else None)
 executive_telemetry=(ExecutiveTelemetry(str(database),ledger=ledger,
  owner_sessions=owner_sessions,runtime_host=None,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 executive_alerts=(ExecutiveAlertQueue(database,owner_sessions=owner_sessions,
  ledger=ledger,owner_id=owner_id) if owner_sessions is not None and owner_id=="FGT" else None)
 executive_briefing=(ExecutiveBriefing(database,owner_sessions=owner_sessions,
  ledger=ledger,telemetry=executive_telemetry,alerts=executive_alerts,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and executive_telemetry is not None and executive_alerts is not None else None)
 external_notifications=(ExternalNotificationPolicy(database,owner_sessions=owner_sessions,
  ledger=ledger,config_path=root/"config"/"external_notifications.json",owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 mailbox=AgentMailbox(database,sessions,encryption_provider=artifact_encryption_provider,owner_id=owner_id,ledger=ledger)
 model_probes={"openrouter_public_catalog":OpenRouterPublicCatalogProbe(),"ollama_local":LocalOllamaProbe()}
 model_evidence_archive=ModelEvidenceArchive(database,ledger,owner_id=owner_id,encryption_provider=artifact_encryption_provider)
 asset_registry=AssetRegistry(database,owner_id=owner_id,owner_sessions=owner_sessions,runtime_sessions=sessions)
 commercial_evidence_store=CommercialEvidenceLedger(database,owner_id=owner_id)
 commercial_evidence=(CommercialEvidenceService(commercial_evidence_store,
  owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 opportunity_registry=(OpportunityRegistry(database,ledger=ledger,owner_sessions=owner_sessions,
  runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 venture_foundry=VentureFoundry(database,ledger,owner_id=owner_id,
  owner_sessions=owner_sessions,runtime_sessions=sessions,governance=institutional_governance)
 prototype_dossiers=(PrototypeDossierService(database,foundry=venture_foundry,ledger=ledger,
  owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 venture_asset_intake=(VentureAssetIntake(foundry=venture_foundry,registry=asset_registry,
  owner_sessions=owner_sessions,owner_id=owner_id) if owner_sessions is not None else None)
 venture_studio=(VentureStudioService(foundry=venture_foundry,asset_intake=venture_asset_intake,
  owner_sessions=owner_sessions,governance=institutional_governance,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and venture_asset_intake is not None
  and institutional_governance is not None else None)
 asset_development=(AssetDevelopmentEngine(database,registry=asset_registry,
  owner_sessions=owner_sessions,owner_id=owner_id) if owner_sessions is not None else None)
 reviewer_authority=OwnerGrantedReviewerAuthority(database,owner_sessions=owner_sessions,
  runtime_sessions=sessions,owner_id=owner_id) if owner_sessions is not None else None
 promptops_registry=(PromptOpsRegistry(database,ledger)
  if owner_sessions is not None and owner_id=="FGT" else None)
 promptops_repository_root=root
 configured_promptops_root=os.environ.get("WI_PROMPTOPS_REPOSITORY_ROOT","").strip()
 if configured_promptops_root:
  candidate=Path(configured_promptops_root)
  if not candidate.is_absolute():
   raise RuntimeHostUnavailable("WI_PROMPTOPS_REPOSITORY_ROOT must be an absolute host-configured path")
  try:
   promptops_repository_root=candidate.resolve(strict=True)
  except OSError as exc:
   raise RuntimeHostUnavailable("WI_PROMPTOPS_REPOSITORY_ROOT does not resolve to an existing checkout") from exc
 promptops_git_inspector=(TrustedGitRepositoryInspector(
  promptops_repository_root,lock_file=database.parent/"wi-promptops-checkout.lock")
  if promptops_registry is not None else None)
 promptops_git_capture_available=False
 promptops_git_capture_status="NOT_CONFIGURED"
 if promptops_git_inspector is not None:
  promptops_git_capture_status="UNAVAILABLE_OR_UNTRUSTED_GIT_CHECKOUT"
  try:
   with promptops_git_inspector.locked_observation() as promptops_observation:
    promptops_git_capture_available=promptops_observation.is_clean is True
    promptops_git_capture_status=("READY" if promptops_git_capture_available
     else "BLOCKED_DIRTY_CHECKOUT")
  except (TrustedGitInspectorError,PermissionError,OSError,ValueError):
   promptops_git_capture_available=False
 promptops_host_adapter=(PromptOpsHostAdapter(
  repo_root=promptops_repository_root,registry=promptops_registry,owner_sessions=owner_sessions,
  inspector=promptops_git_inspector,
  allowed_sources=PromptOpsHostAdapter.DEFAULT_ALLOWED_SOURCES)
  if promptops_registry is not None and promptops_git_inspector is not None else None)
 promptops_evaluation_runner=(PromptOpsEvaluationRunner(
  registry=promptops_registry,reviewer_authority=reviewer_authority)
  if promptops_registry is not None and reviewer_authority is not None else None)
 institutional_graph=(InstitutionalGraph(database,ledger) if owner_sessions is not None else None)
 institutional_graph_access=(InstitutionalGraphOwnerAccess(institutional_graph,owner_sessions)
  if institutional_graph is not None else None)
 decision_journal=(DecisionJournal(database,ledger,owner_id=owner_id,runtime_sessions=sessions)
  if owner_sessions is not None else None)
 authorship_authority=RuntimeArtifactAuthorshipAuthority(database)
 product_lifecycle=(ProductLifecycle(database,registry=asset_registry,
  development=asset_development,owner_sessions=owner_sessions,owner_id=owner_id)
  if asset_development is not None else None)
 asset_review=(AssetReviewService(database,product_lifecycle=product_lifecycle,
  owner_sessions=owner_sessions,owner_id=owner_id,reviewer_authority=reviewer_authority,
  authorship_authority=authorship_authority)
  if product_lifecycle is not None and owner_sessions is not None and reviewer_authority is not None and authorship_authority is not None else None)
 resource_budgets=ResourceBudgetLedger(database=database,ledger=ledger,owner_id=owner_id)
 context_registry=ContextRegistry(database=database,ledger=ledger,owner_id=owner_id,encryption_provider=artifact_encryption_provider)
 artifact_vault=EncryptedArtifactVault(database=database,root=database.parent/"protected-artifacts",ledger=ledger,owner_id=owner_id,encryption_provider=artifact_encryption_provider,resource_budgets=resource_budgets,owner_sessions=owner_sessions,runtime_sessions=sessions)
 agent_memory=(AgentMemoryIndex(database,context_registry=context_registry,
  owner_sessions=owner_sessions,runtime_sessions=sessions,ledger=ledger,artifact_vault=artifact_vault)
  if owner_sessions is not None and owner_id=="FGT" else None)
 skill_candidate_artifacts=ArtifactStore(database.parent/"skill-candidate-artifacts")
 skill_candidates=(SkillCandidateRegistry(database,artifact_store=skill_candidate_artifacts,
  runtime_sessions=sessions,owner_sessions=owner_sessions,ledger=ledger)
  if owner_sessions is not None and owner_id=="FGT" else None)
 reflections=(ReflectionJournal(database,missions=missions,artifact_vault=artifact_vault,
  runtime_sessions=sessions,owner_sessions=owner_sessions,ledger=ledger)
  if owner_sessions is not None and owner_id=="FGT" else None)
 evolution_evaluator=(EvolutionEvaluator(database,candidate_registry=skill_candidates,
  owner_sessions=owner_sessions,ledger=ledger,sandbox_adapter=None)
  if owner_sessions is not None and owner_id=="FGT" and skill_candidates is not None else None)
 academy=(AcademyService(database,ledger=ledger,owner_sessions=owner_sessions,
  runtime_sessions=sessions,knowledge_registry=knowledge_registry,career_service=career_service,
  merit_engine=merit_engine,succession_registry=succession_registry,artifact_vault=artifact_vault,
  curriculum_path=root/"config"/"academy_curriculum.json",
  mentorship_policy_path=root/"config"/"mentorship_policy.json")
  if owner_sessions is not None and owner_id=="FGT" else None)
 commercial_workspace=CommercialOpportunityWorkspace(database,owner_sessions=owner_sessions,commercial_ledger=commercial_evidence_store,owner_id=owner_id)
 business_studio_workspace=(BusinessStudioWorkspace(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 token_readiness=(TokenReadinessRegistry(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 tokenomics_scenarios=(TokenomicsScenarioEngine(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 token_contract_specs=(TokenContractSpecRegistry(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 token_readiness_reviews=(TokenReadinessReviewRegistry(database,owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 token_participation=(TokenParticipationRegistry(database,owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 token_paper_market=(TokenPaperMarketEngine(database,owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 token_disclosures=(TokenDisclosureRegistry(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 token_readiness_overview=(TokenReadinessOverview(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 read_only_pilot=ReadOnlyPilot(database=database,ledger=ledger,owner_id=owner_id,owner_sessions=owner_sessions,runtime_sessions=sessions,registered_agent_ids=[p.agent_id for p in principals])
 runtime=AgentRuntime(database=database,ledger=ledger,missions=missions,scheduler=scheduler,
  policy=policy,gateway=ModelGateway(root/"config"/"model_catalog.json",evidence_verifier=model_evidence_archive.verify_reference),sessions=sessions,
  model_adapters=adapters,artifacts=artifact_vault,tools=tools,resource_budgets=resource_budgets,
  context_registry=context_registry,department_compartments=department_compartments,
  knowledge_registry=knowledge_registry)
 action_reconciler=ActionReconciler(database,owner_id=owner_id,ledger=ledger)
 release_readiness=(ReleaseReadinessService(database,product_lifecycle=product_lifecycle,
  asset_review=asset_review,owner_sessions=owner_sessions,owner_id=owner_id,
  artifact_store=runtime.artifacts,governance=institutional_governance)
  if product_lifecycle is not None and asset_review is not None and owner_sessions is not None
  and institutional_governance is not None else None)
 commercial_catalog=(CommercialCatalogService(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if release_readiness is not None and owner_sessions is not None else None)
 commercial_orders=CommercialOrderService(database,owner_sessions=owner_sessions,owner_id=owner_id,ledger=ledger)
 accounting_book=DoubleEntryBook(database)
 commercial_reconciliation=(CommercialSettlementReconciliation(database,accounting=accounting_book,
  owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id,ledger=ledger)
  if owner_sessions is not None and owner_id=="FGT" else None)
 accounting_chart_templates=(AccountingChartTemplateRegistry(database,owner_sessions=owner_sessions,runtime_sessions=sessions,
  accounting=accounting_book,policy_registry=accounting_policy_registry,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and accounting_policy_registry is not None else None)
 accounting_controls=(AccountingControlService(database,owner_sessions=owner_sessions,runtime_sessions=sessions,
  accounting=accounting_book,chart_templates=accounting_chart_templates,policy_registry=accounting_policy_registry,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and accounting_policy_registry is not None and accounting_chart_templates is not None else None)
 accounting_documents=(AccountingDocumentRegistry(database,owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 channel_governance=(ChannelGovernanceService(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None else None)
 subscription_operations=(SubscriptionOperations(database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None else None)
 customer_success=(CustomerSuccessService(database,owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None else None)
 external_provider_registry=(ExternalProviderRegistry(database,owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 marketplace_job_contracts=(MarketplaceJobContracts(database,owner_sessions=owner_sessions,provider_registry=external_provider_registry,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and external_provider_registry is not None else None)
 marketplace_deliverable_assurance=(MarketplaceDeliverableAssurance(database,owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 revenue_assurance=RevenueAssurance(database)
 financial_operations_workspace=(FinancialOperationsWorkspace(database,owner_sessions=owner_sessions,accounting=accounting_book,revenue_assurance=revenue_assurance,order_service=commercial_orders,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 treasury_compartments=(TreasuryCompartmentRegistry(database,owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 cash_flow_forecast=(CashFlowForecastService(database,owner_sessions=owner_sessions,accounting=accounting_book,treasury_registry=treasury_compartments,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and treasury_compartments is not None else None)
 tax_obligations=(TaxObligationRegistry(database,owner_sessions=owner_sessions,runtime_sessions=sessions,policy_registry=accounting_policy_registry,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and accounting_policy_registry is not None else None)
 accounting_period_close=(AccountingPeriodCloseService(database,owner_sessions=owner_sessions,runtime_sessions=sessions,accounting=accounting_book,accounting_controls=accounting_controls,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and accounting_controls is not None else None)
 financial_recovery=(FinancialRecoveryControlPlane(database,owner_sessions=owner_sessions,runtime_sessions=sessions,artifact_vault=artifact_vault,principals=principals,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 founder_wealth_boundary=(FounderWealthBoundary(owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 founder_personal_database=database.parent/"founder_personal"/"founder_personal.sqlite3"
 founder_personal_ledger=(EventLedger(founder_personal_database)
  if owner_sessions is not None and owner_id=="FGT" else None)
 founder_personal_vault=(EncryptedArtifactVault(founder_personal_database,
  founder_personal_database.parent/"artifacts",founder_personal_ledger,owner_id=owner_id,
  encryption_provider=artifact_encryption_provider,storage_scope_id="founder-personal")
  if owner_sessions is not None and owner_id=="FGT" and founder_personal_ledger is not None else None)
 founder_portfolio_snapshots=(FounderPortfolioSnapshotRegistry(founder_personal_database,
  operational_database=database,owner_sessions=owner_sessions,artifact_vault=founder_personal_vault,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and founder_personal_vault is not None else None)
 founder_portfolio_reconciliation=(FounderPortfolioReconciliationRegistry(str(founder_personal_database),
  owner_sessions=owner_sessions,snapshot_registry=founder_portfolio_snapshots,artifact_vault=founder_personal_vault,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and founder_portfolio_snapshots is not None else None)
 founder_portfolio_risk=(FounderPortfolioRiskAnalytics(owner_sessions=owner_sessions,
  reconciliation_registry=founder_portfolio_reconciliation,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and founder_portfolio_reconciliation is not None else None)
 aqil_market_data_database=database.parent/"institutional_research"/"aqil_market_data.sqlite3"
 aqil_market_data=(InstitutionalMarketDataCatalog(aqil_market_data_database,owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" else None)
 aqil_experiments=(AQILExperimentRegistry(str(aqil_market_data_database),owner_sessions=owner_sessions,market_data_catalog=aqil_market_data,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and aqil_market_data is not None else None)
 aqil_research_pipeline=(AQILResearchPipeline(str(aqil_market_data_database),owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and aqil_market_data is not None else None)
 aqil_paper_portfolio=(AQILPaperPortfolio(str(aqil_market_data_database),owner_sessions=owner_sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and aqil_market_data is not None else None)
 aqil_risk_governance=(AQILRiskGovernance(str(aqil_market_data_database),owner_sessions=owner_sessions,runtime_sessions=sessions,owner_id=owner_id)
  if owner_sessions is not None and owner_id=="FGT" and aqil_market_data is not None else None)
 tokens={p.agent_id:sessions.issue(p.agent_id) for p in principals}
 mailbox_workers={p.agent_id:AgentMailboxWorker(mailbox,agent_id=p.agent_id,
  session_issuer=sessions.issue,response_handler=runtime.generate_mailbox_reply) for p in principals}
 lifecycle=RuntimeHostLifecycle(database=database,ledger=ledger)
 mailbox_processing=(AgentMailboxProcessingSupervisor(mailbox_workers,lifecycle=lifecycle,
  poll_interval_seconds=5,max_messages_per_cycle=1)
  if agent_execution_ready and mailbox.protection_ready and artifact_vault.protection_ready
  and context_registry.protection_ready and principals else None)
 watchdog=RuntimeWatchdog(database=database,ledger=ledger,lifecycle=lifecycle)
 supervisor=RuntimeSupervisor(database=database,ledger=ledger,runtime=runtime,
  session_issuer=sessions.issue,agent_ids=[p.agent_id for p in principals],owner_id=owner_id,
  owner_sessions=owner_sessions,shutdown_event=lifecycle.shutdown_event,
  shutdown_lock=lifecycle.shutdown_lock,lifecycle=lifecycle)
 worker_execution_ready=bool(agent_execution_ready and artifact_vault.protection_ready
  and context_registry.protection_ready)
 presence_service=PresenceService(ledger,root/"config"/"office_layout.json")
 assignment_manifest=json.loads((root/"config"/"headquarters_presence_assignments.json").read_text(encoding="utf-8"))
 if assignment_manifest.get("schema_version")!="1.0.0" or not isinstance(assignment_manifest.get("assignments"),dict):
  raise RuntimeHostUnavailable("Headquarters presence assignment manifest is invalid")
 office_assignments=assignment_manifest["assignments"]
 principal_ids={p.agent_id for p in principals}
 headquarters_presence_ready=bool(principals) and set(office_assignments)==principal_ids
 if headquarters_presence_ready:
  worker_heartbeat=HeadquartersWorkerHeartbeat(database=database,ledger=ledger,
   presence_service=presence_service,assignments=office_assignments,
   runtime_versions={p.agent_id:p.runtime_version for p in principals})
 else:
  worker_heartbeat=DurableWorkerHeartbeat(database=database,ledger=ledger)
 worker_pool=(WorkerSupervisor(runtime,workers={p.agent_id:tokens[p.agent_id] for p in principals},
  max_workers=min(8,len(principals)),heartbeat=worker_heartbeat,session_issuer=sessions.issue,lifecycle=lifecycle)
  if worker_execution_ready and principals else None)
 schedule_registry=ScheduleRegistry(database=database,ledger=ledger,missions=missions,scheduler=scheduler)
 schedule_poller=SchedulePoller(schedule_registry,min_interval_seconds=15,max_lookback_days=366)
 operations=RuntimeOperationsSupervisor(database=database,ledger=ledger,lifecycle=lifecycle,
  watchdog=watchdog,schedule_poller=schedule_poller,mailbox=mailbox,
  artifact_vault=artifact_vault,context_registry=context_registry,owner_id=owner_id,
  owner_sessions=owner_sessions,owner_session_issuer=owner_sessions.issue)
 # This registry is a trusted in-process composition object. It contains authority
 # objects, a token issuer and live agent bearer tokens; never serialize it or expose
 # it directly through an HTTP/API boundary. Public adapters must project safe DTOs.
 host_result={"presence_service":presence_service,"headquarters_presence_ready":headquarters_presence_ready,"lifecycle":lifecycle,"operations":operations,"watchdog":watchdog,"key_rotation":key_rotation,"process_manager":process_manager_adapter,"model_probes":model_probes,"model_evidence_archive":model_evidence_archive,"provider_execution_ready":provider_execution_ready,"agent_execution_ready":agent_execution_ready,"worker_execution_ready":worker_execution_ready,"runtime":runtime,"sessions":sessions,"profile_store":profile_store,"scheduler":scheduler,"missions":missions,"plan_dispatcher":plan_dispatcher,"owner_id":owner_id,"runtime_administration":runtime_administration,"whetzy_governance_gateway":whetzy_governance_gateway,"whetzy_github_reader":whetzy_github_reader,
  "owner_channel":owner_channel,"council_governance":council_governance,"institutional_governance":institutional_governance,"executive_authority":executive_authority,"executive_telemetry":executive_telemetry,"executive_alerts":executive_alerts,"executive_briefing":executive_briefing,"external_notifications":external_notifications,"mailbox":mailbox,"mailbox_workers":mailbox_workers,"mailbox_processing":mailbox_processing,
  "supervisor":supervisor,"worker_heartbeat":worker_heartbeat,"worker_supervisor":worker_pool,"schedule_registry":schedule_registry,"schedule_poller":schedule_poller,"resource_budgets":resource_budgets,"action_reconciler":action_reconciler,"context_registry":context_registry,"agent_memory":agent_memory,"skill_candidates":skill_candidates,"artifact_vault":artifact_vault,"reflections":reflections,"evolution_evaluator":evolution_evaluator,"academy":academy,
  "knowledge_registry":knowledge_registry,"career_service":career_service,
  "merit_engine":merit_engine,"succession_registry":succession_registry,
  "read_only_pilot":read_only_pilot,
  "asset_registry":asset_registry,"commercial_evidence":commercial_evidence,"opportunity_registry":opportunity_registry,
  "venture_foundry":venture_foundry,"prototype_dossiers":prototype_dossiers,"venture_asset_intake":venture_asset_intake,"venture_studio":venture_studio,
  "asset_development":asset_development,"product_lifecycle":product_lifecycle,
  "asset_review":asset_review,"release_readiness":release_readiness,"commercial_catalog":commercial_catalog,"commercial_orders":commercial_orders,"commercial_reconciliation":commercial_reconciliation,"commercial_workspace":commercial_workspace,"business_studio_workspace":business_studio_workspace,"token_readiness":token_readiness,"tokenomics_scenarios":tokenomics_scenarios,"token_contract_specs":token_contract_specs,"token_readiness_reviews":token_readiness_reviews,"token_participation":token_participation,"token_paper_market":token_paper_market,"token_disclosures":token_disclosures,"token_readiness_overview":token_readiness_overview,"accounting_book":accounting_book,"channel_governance":channel_governance,
  "subscription_operations":subscription_operations,"customer_success":customer_success,"external_provider_registry":external_provider_registry,"agent_contribution_projection":contribution_projection,"agent_reward_simulator":reward_simulator,"agent_economy_policy_registry":economy_policy_registry,"accounting_policy_registry":accounting_policy_registry,"accounting_chart_templates":accounting_chart_templates,"accounting_controls":accounting_controls,"accounting_documents":accounting_documents,"contribution_integrity":contribution_integrity,"marketplace_job_contracts":marketplace_job_contracts,"marketplace_deliverable_assurance":marketplace_deliverable_assurance,
  "revenue_assurance":revenue_assurance,"financial_operations_workspace":financial_operations_workspace,"treasury_compartments":treasury_compartments,"cash_flow_forecast":cash_flow_forecast,"tax_obligations":tax_obligations,"accounting_period_close":accounting_period_close,"financial_recovery":financial_recovery,"founder_wealth_boundary":founder_wealth_boundary,"founder_portfolio_snapshots":founder_portfolio_snapshots,"founder_portfolio_reconciliation":founder_portfolio_reconciliation,"founder_portfolio_risk":founder_portfolio_risk,"aqil_market_data":aqil_market_data,"aqil_experiments":aqil_experiments,"aqil_research_pipeline":aqil_research_pipeline,"aqil_paper_portfolio":aqil_paper_portfolio,"aqil_risk_governance":aqil_risk_governance,
  "session_tokens":tokens,"agent_ids":[p.agent_id for p in principals],"principals":principals,
  "owner_sessions":owner_sessions,"reviewer_authority":reviewer_authority,"institutional_graph_access":institutional_graph_access,"decision_journal":decision_journal,
  "promptops_registry":promptops_registry,"promptops_git_inspector":promptops_git_inspector,
  "promptops_host_adapter":promptops_host_adapter,"promptops_evaluation_runner":promptops_evaluation_runner,
  "promptops_git_capture_available":promptops_git_capture_available,
  "promptops_git_capture_status":promptops_git_capture_status,
  "tools":tools,"policy":policy,"owner_id":owner_id,
  "model_adapters":sorted(adapters),"tool_adapters":sorted(tools),"session_issuer":sessions.issue,"status":"PREPARED_NOT_STARTED"}
 if executive_telemetry is not None: executive_telemetry.runtime_host = host_result
 return host_result
