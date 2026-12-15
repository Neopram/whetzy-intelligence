"""HTTP contract tests for the read-only, loopback WI Headquarters prototype."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from wi.customer_success import CustomerSuccessService
from wi.external_provider_registry import ExternalProviderRegistry
from wi.marketplace_job_contracts import MarketplaceJobContracts
from wi.marketplace_deliverable_assurance import MarketplaceDeliverableAssurance
from wi.agent_contribution_projection import AgentContributionProjection
from wi.contribution_integrity import ContributionIntegrityAnalyzer
from wi.agent_reward_simulator import AgentRewardSimulator
from wi.agent_economy_policies import AgentEconomyPolicyRegistry
from wi.accounting_policy_registry import AccountingPolicyRegistry
from wi.accounting import DoubleEntryBook
from wi.accounting_chart_templates import AccountingChartTemplateRegistry
from wi.accounting_controls import AccountingControlService
from wi.commercial_orders import CommercialOrderService, OrderAuthorizationDenied
from wi.revenue_assurance import RevenueAssurance
from wi.financial_operations_workspace import FinancialOperationsWorkspace
from wi.treasury_compartments import TreasuryCompartmentRegistry
from wi.cash_flow_forecast import CashFlowForecastService
from wi.tax_obligations import TaxObligationRegistry
from wi.accounting_period_close import AccountingPeriodCloseService
from wi.financial_recovery import FinancialRecoveryControlPlane
from wi.token_readiness import TokenReadinessRegistry
from wi.tokenomics_scenarios import TokenomicsScenarioEngine
from wi.token_contract_specs import TokenContractSpecRegistry
from wi.token_readiness_reviews import TokenReadinessReviewRegistry
from wi.token_participation import TokenParticipationRegistry
from wi.accounting_document_registry import AccountingDocumentRegistry
from wi.institutional_governance import InstitutionalGovernanceEngine
from wi.continuity import inspect_history
from wi.ledger import EventLedger
from wi.knowledge import KnowledgeStore
from wi.whetzy_stewardship import WhetzyStewardship
from wi.mission_control import Handler, attach_runtime_host
from wi.presence import PresenceService
from wi.owner_auth import OwnerSessionAuthority, OwnerAuthenticationError
from wi.profiles import ProfileStore
from wi.operations import OperationsStore
from wi.research_intelligence import ResearchIntelligence
from wi.review_authorities import OwnerGrantedReviewerAuthority
from wi.coordination import CoordinationFabric
from wi.public_web_research import PublicWebResearch
from wi.learning_memory import LearningMemory
from wi.mailbox import AgentMailbox
from wi.model_probes import ModelEvidenceArchive
from wi.resource_budgets import ResourceBudgetLedger
from wi.reconciliation import ActionReconciler
from wi.read_only_pilot import ReadOnlyPilot
from wi.commercial_workspace import CommercialOpportunityWorkspace
from wi.business_studio import BusinessStudioWorkspace
from wi.venture import VentureFoundry
from wi.asset_registry import AssetRegistry
from wi.venture_asset_intake import VentureAssetIntake
from wi.venture_studio import VentureStudioService
from wi.asset_development import AssetDevelopmentEngine
from wi.asset_lifecycle import ProductLifecycle
from wi.runtime import AgentPrincipal, SessionAuthority, ArtifactStore, RuntimeDenied
from wi.context_registry import ContextRegistry
from wi.artifact_vault import ArtifactAccessDenied, EncryptedArtifactVault
from wi.agent_memory import AgentMemoryIndex
from wi.skill_candidates import SkillCandidateRegistry
from wi.reflections import ReflectionJournal
from wi.missions import MissionStore
from wi.scheduler import TaskScheduler
from wi.mission_plan_dispatcher import MissionPlanDispatcher
from wi.evolution_evaluator import EvolutionEvaluator
from wi.academy import AcademyService
from wi.training import KnowledgeRegistry
from wi.career import CareerService
from wi.merit import MeritEngine
from wi.succession import SuccessionRegistry


class HttpModelProbe:
    def probe(self):
        import base64, hashlib
        raw=b'{"data":[]}'
        digest=hashlib.sha256(raw).hexdigest()
        return {'provider':'OpenRouter','source':'https://openrouter.ai/api/v1/models',
            'observed_at':'2026-11-25T00:00:00+00:00','snapshot_sha256':digest,
            'evidence_ref':'sha256:'+digest,
            'snapshot_content_b64':base64.b64encode(raw).decode('ascii'),
            'public_zero_price_candidates':[],'candidate_enablement_allowed':False,
            'access_token':'must-not-leak','environment':{'SECRET':'must-not-leak'},
            'arbitrary_nested_data':{'credential':'must-not-leak'}}

class HttpRuntimeOperations:
    def __init__(self):
        self.calls=0
    def retention_preview(self, *, owner_id, limit=500):
        self.calls+=1
        if owner_id!="owner": raise PermissionError()
        return {"status":"READY","read_only":True,"mutations_performed":False,
                "mailbox":{"payloads_eligible":2},"artifacts":{"artifacts_eligible":3}}


class HttpProcessManager:
    def __init__(self):
        self.calls=0
    def status(self, *, timeout_seconds=10):
        self.calls+=1
        return {"available":True,"manager":"test","state":"STOPPED","main_pid":1234,
                "access_token":"must-not-leak","environment":{"SECRET":"must-not-leak"},
                "checks":{"database":True}}


class HttpMailboxCipher:
    def encrypt(self, value: bytes) -> bytes:
        return b'http-test:' + value[::-1]
    def decrypt(self, value: bytes) -> bytes:
        if not value.startswith(b'http-test:'):
            raise ValueError('invalid test ciphertext')
        return value[len(b'http-test:'):][::-1]


class MissionControlHttpTests(unittest.TestCase):
    """Exercise the browser-facing API without requiring a browser or external service."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "wi.sqlite3"
        self.ledger = EventLedger(self.database)
        self.whetzy_stewardship = WhetzyStewardship(self.database, self.ledger, owner_id=None)
        self.operations = OperationsStore(self.database,self.ledger,owner_id="owner",
            department_catalog=Path(__file__).resolve().parents[1]/"config"/"departments.json")
        self.research_intelligence = ResearchIntelligence(self.database,self.ledger,owner_id="owner")
        self.coordination = CoordinationFabric(self.database,self.ledger,verify_token=lambda token: {"actor_id":"owner","role":"OWNER"}, agent_directory=lambda: {"test-agent":{}},owner_id="owner")
        self.public_web_research = PublicWebResearch(self.database,self.ledger,daily_limit=2)
        self.learning_memory = LearningMemory(self.database,self.ledger,owner_id="owner")
        self.profiles = ProfileStore(self.database, self.ledger)
        self.profiles.create(
            agent_id="test-agent",
            display_name="Test Agent",
            department="whetzy",
            role="quality assurance",
            runtime_version="runtime-v1",
            metadata={"avatar":{"asset_id":"avatar-test","asset_status":"BRIEF_ONLY_NOT_RENDERED"},
                      "mentorship":{"role_mentor":"WI","status":"PROPOSED"},
                      "interests":{"declared":["testing"],"observed":[]}},
        )
        self.ledger.append(
            actor_id="test-agent",
            actor_version="model:test",
            domain="whetzy",
            event_type="test.evidence.recorded",
            aggregate_id="test-agent",
            correlation_id="test-agent",
            payload={"evidence_ref": "fixture:test-1"},
        )
        self.ledger.append(
            actor_id="test-agent",
            actor_version="model:test",
            domain="whetzy",
            event_type="agent.location.changed",
            aggregate_id="test-agent",
            correlation_id="test-agent",
            payload={"schema_version": "1.0.0", "session_ref": "session:test-1", "location_id": "engineering", "floor_id": "whetzy",
                     "status": "WORKING", "mission_id": "mission:test"},
        )
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.server.ledger = self.ledger
        self.server.knowledge = KnowledgeStore(self.database, self.ledger, owner_id='owner')
        self.server.whetzy_stewardship = self.whetzy_stewardship
        self.server.operations = self.operations
        self.server.research_intelligence = self.research_intelligence
        self.server.coordination = self.coordination
        self.server.public_web_research = self.public_web_research
        self.server.learning_memory = self.learning_memory
        self.server.database = str(self.database)
        self.server.owner_sessions = OwnerSessionAuthority(
            b"mission-control-owner-session-secret-32bytes", self.database,
            owner_id="owner", ttl_seconds=300)
        self.server.knowledge.owner_sessions = self.server.owner_sessions
        self.server.research_intelligence.owner_sessions = self.server.owner_sessions
        self.server.public_web_research.owner_sessions = self.server.owner_sessions
        self.server.public_web_research.owner_id = "owner"
        self.memory_owner_sessions = OwnerSessionAuthority(
            b"mission-control-fgt-owner-session-secret-32bytes", self.database,
            owner_id="FGT", ttl_seconds=300)
        self.server.memory_owner_sessions = self.memory_owner_sessions
        self.memory_owner_token = self.memory_owner_sessions.issue()
        self.owner_token = self.memory_owner_token
        self.profiles.owner_sessions = self.memory_owner_sessions
        def verify_principal(token):
            try:
                identity = self.server.owner_sessions.verify(token)
                return {"actor_id": identity.owner_id, "role": "OWNER", "compartments": ["GLOBAL"]}
            except OwnerAuthenticationError:
                pass
            try:
                identity = self.memory_owner_sessions.verify(token)
                return {"actor_id": identity.owner_id, "role": "OWNER", "compartments": ["GLOBAL"]}
            except OwnerAuthenticationError:
                pass
            try:
                _, principal = self.agent_sessions.verify(token)
                return {"actor_id": principal.agent_id, "role": "AGENT",
                    "departments": list(principal.departments),
                    "compartments": list(principal.departments)}
            except Exception:
                raise PermissionError("Invalid Owner or agent session") from None
        self.server.verify_principal = verify_principal
        self.agent_sessions = SessionAuthority(b'mission-control-agent-session-secret-32bytes', [
            AgentPrincipal('mail-sender','v1',('core',),('research',)),
            AgentPrincipal('mail-recipient','v1',('core',),('research',)),
            AgentPrincipal('memory-agent','runtime-memory',('research','core'),('analysis',)),
            AgentPrincipal('academy-assessor','runtime-academy-assessor',('research','core'),('academy-assessor','review')),
            AgentPrincipal('pilot-reviewer','runtime-pilot-reviewer',('global-audit',),('quality-assurance',)),
            AgentPrincipal('legal-reviewer','runtime-legal-reviewer',('legal-compliance',),('review',)),
            AgentPrincipal('research-agent','runtime-token-research',('research',),('read',)),
            AgentPrincipal('whetzy-token-agent','runtime-whetzy-token',('whetzy',),('read',)),
            AgentPrincipal('test-agent','runtime-v1',('whetzy',),('presence',)),
            AgentPrincipal('mission-orchestrator','runtime-governance',('core',),('governance',)),
            AgentPrincipal('system-improver','runtime-governance',('core',),('governance',)),
            AgentPrincipal('security-guardian','runtime-governance',('core',),('governance',)),
        ], database=self.database)
        self.agent_tokens = {'mail-sender':self.agent_sessions.issue('mail-sender'),
                             'mail-recipient':self.agent_sessions.issue('mail-recipient'),
                             'memory-agent':self.agent_sessions.issue('memory-agent'),
                             'academy-assessor':self.agent_sessions.issue('academy-assessor'),
                             'pilot-reviewer':self.agent_sessions.issue('pilot-reviewer'),
                             'legal-reviewer':self.agent_sessions.issue('legal-reviewer'),
                             'research-agent':self.agent_sessions.issue('research-agent'),
                             'whetzy-token-agent':self.agent_sessions.issue('whetzy-token-agent'),
                             'test-agent':self.agent_sessions.issue('test-agent'),
                             'mission-orchestrator':self.agent_sessions.issue('mission-orchestrator'),
                             'system-improver':self.agent_sessions.issue('system-improver'),
                             'security-guardian':self.agent_sessions.issue('security-guardian')}
        self.institutional_governance = InstitutionalGovernanceEngine(self.database,self.ledger,
            chamber_config=Path(__file__).resolve().parents[1]/'config'/'chamber_governance.json',
            agent_config=Path(__file__).resolve().parents[1]/'config'/'agents.json',
            owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,owner_id='FGT')
        self.mailbox = AgentMailbox(self.database,self.agent_sessions,
            encryption_provider=HttpMailboxCipher(),owner_id='owner')
        self.model_evidence_archive = ModelEvidenceArchive(self.database,self.ledger,owner_id='owner')
        self.resource_budgets = ResourceBudgetLedger(self.database,self.ledger,owner_id='owner')
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE runtime_action_requests(
                agent_id TEXT NOT NULL,idempotency_key TEXT NOT NULL,request_hash TEXT NOT NULL,
                mission_id TEXT,status TEXT NOT NULL,result_json TEXT,created_at TEXT NOT NULL,
                completed_at TEXT,PRIMARY KEY(agent_id,idempotency_key))""")
            db.execute("""INSERT INTO runtime_action_requests
                (agent_id,idempotency_key,request_hash,mission_id,status,created_at)
                VALUES('mail-sender','http-action-key-001','hash','mission-http','UNCERTAIN','now')""")
        self.action_reconciler = ActionReconciler(self.database,owner_id='owner',ledger=self.ledger)
        import time
        period=time.strftime("%Y-%m-%d",time.gmtime())
        self.resource_budgets.set_limit(owner_id='owner',dimension='tool',scope_id='http-tool',
            period=period,max_units=10)
        action_budget_id="tool:"+hashlib.sha256(b"mail-sender:http-action-key-001").hexdigest()
        self.resource_budgets.reserve_auxiliary(request_id=action_budget_id,actor_id='mail-sender',
            dimension='tool',scope_id='http-tool',correlation_id='mission-http',
            period=period,estimated_units=4)
        self.contexts = ContextRegistry(self.database,self.ledger,owner_id='FGT',
            encryption_provider=HttpMailboxCipher())
        self.artifact_vault = EncryptedArtifactVault(self.database,self.root/'protected-artifacts',
            self.ledger,owner_id='FGT',encryption_provider=HttpMailboxCipher(),
            owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions)
        self.financial_recovery = FinancialRecoveryControlPlane(self.database,
            owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,
            artifact_vault=self.artifact_vault,
            principals=[self.agent_sessions.get_principal(x) for x in self.agent_tokens],owner_id='FGT')
        self.token_readiness = TokenReadinessRegistry(self.database,owner_sessions=self.memory_owner_sessions,owner_id='FGT')
        self.tokenomics_scenarios = TokenomicsScenarioEngine(self.database,owner_sessions=self.memory_owner_sessions,owner_id='FGT')
        self.token_contract_specs = TokenContractSpecRegistry(self.database,owner_sessions=self.memory_owner_sessions,owner_id='FGT')
        self.token_readiness_reviews = TokenReadinessReviewRegistry(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,owner_id='FGT')
        self.token_participation = TokenParticipationRegistry(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,owner_id='FGT')
        self.agent_memory = AgentMemoryIndex(self.database,context_registry=self.contexts,
            owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,
            ledger=self.ledger,artifact_vault=self.artifact_vault)
        self.skill_candidates = SkillCandidateRegistry(self.database,
            artifact_store=ArtifactStore(self.root/'skill-candidates'),
            runtime_sessions=self.agent_sessions,owner_sessions=self.memory_owner_sessions,
            ledger=self.ledger)
        self.evolution_evaluator = EvolutionEvaluator(self.database,
            candidate_registry=self.skill_candidates,owner_sessions=self.memory_owner_sessions,
            ledger=self.ledger,sandbox_adapter=None)
        self.knowledge_registry = KnowledgeRegistry(self.database,self.ledger)
        self.career_service = CareerService(self.ledger)
        self.merit_engine = MeritEngine(self.ledger)
        self.succession_registry = SuccessionRegistry(self.database,self.ledger,owner_id='FGT')
        self.academy = AcademyService(self.database,ledger=self.ledger,
            owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,
            knowledge_registry=self.knowledge_registry,career_service=self.career_service,
            merit_engine=self.merit_engine,succession_registry=self.succession_registry,
            artifact_vault=self.artifact_vault)
        self.missions = MissionStore(self.database,self.ledger,owner_id='FGT')
        self.reflections = ReflectionJournal(self.database,missions=self.missions,
            artifact_vault=self.artifact_vault,runtime_sessions=self.agent_sessions,
            owner_sessions=self.memory_owner_sessions,ledger=self.ledger)
        self.venture_foundry = VentureFoundry(self.database,self.ledger,owner_id='FGT',
            owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,
            governance=self.institutional_governance)
        self.asset_registry = AssetRegistry(self.database,owner_id='FGT',owner_sessions=self.memory_owner_sessions)
        self.asset_registry.register(actor_id='FGT',owner_session=self.memory_owner_token,
            asset_id='asset-studio-test',asset_type='PRODUCT',
            name='Studio test asset',owner_id='FGT',purpose='Internal test only',license='UNVERIFIED',
            cost_model='EUR 0',quota={'external_operations':0},data_class='INTERNAL',
            permissions={'network':False,'publication':False,'deployment':False,'payments':False},
            dependencies=[],sla={'status':'PROPOSED_ONLY'},risk_level='R1',
            evidence_refs=['source:asset:1'],rollback_plan='Keep unpublished and retire if needed')
        self.asset_registry.transition(actor_id='FGT',owner_session=self.memory_owner_token,
            asset_id='asset-studio-test',
            to_state='UNDER_REVIEW',evidence_refs=['review:asset:1'])
        self.asset_registry.transition(actor_id='FGT',owner_session=self.memory_owner_token,
            asset_id='asset-studio-test',
            to_state='APPROVED',approval_ref='approval:asset:1',evidence_refs=['review:asset:2'])
        self.asset_development = AssetDevelopmentEngine(self.database,registry=self.asset_registry,
            owner_sessions=self.memory_owner_sessions,owner_id='FGT')
        self.product_lifecycle = ProductLifecycle(self.database,registry=self.asset_registry,
            development=self.asset_development,owner_sessions=self.memory_owner_sessions,owner_id='FGT')
        self.venture_intake = VentureAssetIntake(foundry=self.venture_foundry,
            registry=self.asset_registry,owner_sessions=self.memory_owner_sessions,owner_id='FGT')
        self.venture_studio = VentureStudioService(foundry=self.venture_foundry,
            asset_intake=self.venture_intake,owner_sessions=self.memory_owner_sessions,
            governance=self.institutional_governance,owner_id='FGT')
        self.customer_success = CustomerSuccessService(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,owner_id='FGT')
        self.external_provider_registry = ExternalProviderRegistry(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,owner_id='FGT')
        self.marketplace_job_contracts = MarketplaceJobContracts(self.database,owner_sessions=self.memory_owner_sessions,provider_registry=self.external_provider_registry,owner_id='FGT')
        self.marketplace_deliverable_assurance = MarketplaceDeliverableAssurance(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,owner_id='FGT')
        self.agent_contribution_projection = AgentContributionProjection(ledger=self.ledger,owner_sessions=self.memory_owner_sessions,agent_ids=['mail-sender','mail-recipient','memory-agent','academy-assessor','pilot-reviewer'],owner_id='FGT')
        self.agent_economy_policy_registry = AgentEconomyPolicyRegistry(self.database,owner_sessions=self.memory_owner_sessions,owner_id='FGT')
        self.accounting_policy_registry = AccountingPolicyRegistry(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,owner_id='FGT')
        self.accounting_book = DoubleEntryBook(self.database)
        self.accounting_chart_templates = AccountingChartTemplateRegistry(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,accounting=self.accounting_book,policy_registry=self.accounting_policy_registry,owner_id='FGT')
        self.accounting_documents = AccountingDocumentRegistry(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,owner_id='FGT')
        self.commercial_orders = CommercialOrderService(self.database,owner_sessions=self.memory_owner_sessions,owner_id='FGT')
        self.financial_operations_workspace = FinancialOperationsWorkspace(self.database,owner_sessions=self.memory_owner_sessions,accounting=self.accounting_book,revenue_assurance=RevenueAssurance(self.database),order_service=self.commercial_orders,owner_id='FGT')
        self.treasury_compartments = TreasuryCompartmentRegistry(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,owner_id='FGT')
        self.cash_flow_forecast = CashFlowForecastService(self.database,owner_sessions=self.memory_owner_sessions,accounting=self.accounting_book,treasury_registry=self.treasury_compartments,owner_id='FGT')
        self.tax_obligations = TaxObligationRegistry(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,policy_registry=self.accounting_policy_registry,owner_id='FGT')
        self.accounting_controls = AccountingControlService(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,accounting=self.accounting_book,chart_templates=self.accounting_chart_templates,policy_registry=self.accounting_policy_registry,owner_id='FGT')
        self.accounting_period_close = AccountingPeriodCloseService(self.database,owner_sessions=self.memory_owner_sessions,runtime_sessions=self.agent_sessions,accounting=self.accounting_book,accounting_controls=self.accounting_controls,owner_id='FGT')
        self.agent_reward_simulator = AgentRewardSimulator(projection=self.agent_contribution_projection,policy_registry=self.agent_economy_policy_registry)
        self.contribution_integrity = ContributionIntegrityAnalyzer(ledger=self.ledger,owner_sessions=self.memory_owner_sessions,agent_ids=['mail-sender','mail-recipient','memory-agent','academy-assessor','pilot-reviewer'],owner_id='FGT')
        self.server.runtime_host = {'mailbox':self.mailbox,
            'model_probes':{'openrouter_public_catalog':HttpModelProbe()},
            'model_evidence_archive':self.model_evidence_archive,
            'resource_budgets':self.resource_budgets,
            'action_reconciler':self.action_reconciler,
            'read_only_pilot':ReadOnlyPilot(self.database,self.ledger,owner_id='owner',
                owner_sessions=self.server.owner_sessions,runtime_sessions=self.agent_sessions,
                registered_agent_ids=['mail-sender','mail-recipient','memory-agent','academy-assessor','pilot-reviewer']),
            'process_manager':HttpProcessManager(),
            'operations':HttpRuntimeOperations(),
            'agent_memory':self.agent_memory,'skill_candidates':self.skill_candidates,
            'evolution_evaluator':self.evolution_evaluator,'academy':self.academy,
            'knowledge_registry':self.knowledge_registry,'career_service':self.career_service,
            'merit_engine':self.merit_engine,'succession_registry':self.succession_registry,
            'reflections':self.reflections,'profile_store':self.profiles,
            'agent_ids':['test-agent'],'principals':[self.agent_sessions.get_principal('test-agent')],
            'presence_service':PresenceService(self.ledger,Path(__file__).resolve().parents[1]/'config'/'office_layout.json'),
            'context_registry':self.contexts,
            'artifact_vault':self.artifact_vault,
            'commercial_workspace':CommercialOpportunityWorkspace(self.database,
                owner_sessions=self.memory_owner_sessions,owner_id='FGT'),
            'business_studio_workspace':BusinessStudioWorkspace(self.database,
                owner_sessions=self.memory_owner_sessions,owner_id='FGT'),
            'token_readiness':self.token_readiness,
            'tokenomics_scenarios':self.tokenomics_scenarios,
            'token_contract_specs':self.token_contract_specs,
            'token_readiness_reviews':self.token_readiness_reviews,
            'token_participation':self.token_participation,
            'venture_studio':self.venture_studio,'customer_success':self.customer_success,'external_provider_registry':self.external_provider_registry,'marketplace_job_contracts':self.marketplace_job_contracts,'marketplace_deliverable_assurance':self.marketplace_deliverable_assurance,'agent_contribution_projection':self.agent_contribution_projection,'agent_reward_simulator':self.agent_reward_simulator,'agent_economy_policy_registry':self.agent_economy_policy_registry,'accounting_policy_registry':self.accounting_policy_registry,'accounting_chart_templates':self.accounting_chart_templates,'accounting_documents':self.accounting_documents,'accounting_controls':self.accounting_controls,'accounting_period_close':self.accounting_period_close,'financial_recovery':self.financial_recovery,'commercial_orders':self.commercial_orders,'financial_operations_workspace':self.financial_operations_workspace,'treasury_compartments':self.treasury_compartments,'cash_flow_forecast':self.cash_flow_forecast,'tax_obligations':self.tax_obligations,'institutional_governance':self.institutional_governance,'contribution_integrity':self.contribution_integrity,
            'asset_development':self.asset_development,'product_lifecycle':self.product_lifecycle}
        self.coordination.verify_token = verify_principal
        mission_store = MissionStore(self.database, self.ledger, owner_id="owner")
        scheduler = TaskScheduler(self.database, self.ledger, mission_store, owner_id="owner")
        dispatcher = MissionPlanDispatcher(database=str(self.database), ledger=self.ledger,
            owner_id="owner", principals=[AgentPrincipal("test-agent", "runtime-v1",
                ("whetzy",), ("python",), True, "C2", ("WHETZY",))],
            department_compartments={"whetzy":"WHETZY"},
            knowledge_registry=self.knowledge_registry)
        self.server.runtime_host.update({"plan_dispatcher": dispatcher, "owner_id": "owner",
                                           "scheduler": scheduler, "missions": mission_store})
        self.owner_session = self.server.owner_sessions.issue()
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def request(self, path: str, *, method: str = "GET", headers: dict | None = None):
        request_headers=dict(headers or {})
        if method.upper()=="POST":
            request_headers.setdefault("Origin",self.base)
        request = Request(self.base + path, method=method, headers=request_headers)
        return urlopen(request, timeout=3)

    def request_json(self, path: str, payload: dict, *, token: str = "", method: str = 'POST'):
        data=json.dumps(payload).encode('utf-8')
        request=Request(self.base+path,data=data,method=method,
            headers={'Authorization':'Bearer '+token,'Content-Type':'application/json',
                     'Origin':self.base})
        return urlopen(request,timeout=3)
    def test_authenticated_agent_presence_is_bound_to_runtime_identity_and_ledger(self):
        payload={"floor_id":"whetzy","location_id":"engineering","status":"WORKING",
                 "mission_id":"mission:presence-http"}
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request_json("/api/agent/presence",payload,token="")
        self.assertEqual(401,unauthenticated.exception.code)
        with self.request_json("/api/agent/presence",payload,
                               token=self.agent_tokens["test-agent"]) as response:
            result=json.loads(response.read())
        self.assertEqual("test-agent",result["agent_id"])
        events=self.ledger.list_events(limit=10,latest=True)
        event=next(e for e in events if e.event_id==result["event_id"])
        self.assertEqual("agent.location.changed",event.event_type)
        self.assertEqual("test-agent",event.actor_id)
        self.assertEqual("runtime-v1",event.actor_version)
        self.assertTrue(event.payload["session_ref"].startswith("session-sha256:"))
        self.assertNotIn(self.agent_tokens["test-agent"],event.payload["session_ref"])
        with self.request("/api/presence",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            current=json.loads(response.read())
        self.assertTrue(any(item["agent_id"]=="test-agent" and item["location_id"]=="engineering"
                            for item in current))

    def test_agent_cannot_emit_presence_for_unregistered_runtime_profile(self):
        payload={"floor_id":"whetzy","location_id":"engineering","status":"IDLE"}
        with self.assertRaises(HTTPError) as denied:
            self.request_json("/api/agent/presence",payload,token=self.agent_tokens["memory-agent"])
        self.assertEqual(403,denied.exception.code)

    def test_owner_academy_artifact_review_grants_are_scoped_and_revocable(self):
        assessor=self.agent_sessions.get_principal("academy-assessor")
        department=assessor.departments[0]
        artifact=self.artifact_vault.put({"work":"learner output"},actor_id="learner",
            department=department,allowed_agents=["learner"],data_class="INTERNAL")
        payload={"artifact_ref":artifact["artifact_ref"],"learner_id":"learner",
            "assessor_id":"academy-assessor","department":department,
            "review_case_id":"assessment-http-01","reason_ref":"owner-review:http-01"}
        with self.request_json("/api/owner/academy/artifact-review-grants",payload,
                               token=self.memory_owner_token) as response:
            grant=json.loads(response.read())
        self.assertEqual(grant["status"],"GRANTED")
        with self.assertRaises(HTTPError) as unknown_field:
            self.request_json("/api/owner/academy/artifact-review-grants",
                {**payload,"owner_id":"spoofed"},token=self.memory_owner_token)
        self.assertEqual(400,unknown_field.exception.code)
        value=self.artifact_vault.get_for_review(artifact_ref=artifact["artifact_ref"],
            assessor_id="academy-assessor",department=department,learner_id="learner",
            review_case_id="assessment-http-01",
            assessor_token=self.agent_tokens["academy-assessor"])
        self.assertEqual(value,{"work":"learner output"})
        with self.assertRaises(HTTPError) as wrong_case:
            self.request_json("/api/owner/academy/artifact-review-grants/revoke",
                {"grant_id":grant["grant_id"],"reason_ref":"owner-review:revoke-http-01"},
                token=self.agent_tokens["academy-assessor"])
        self.assertEqual(wrong_case.exception.code,403)
        with self.request_json("/api/owner/academy/artifact-review-grants/revoke",
            {"grant_id":grant["grant_id"],"reason_ref":"owner-review:revoke-http-01"},
            token=self.memory_owner_token) as response:
            revoked=json.loads(response.read())
        self.assertEqual(revoked["status"],"REVOKED")
        with self.assertRaises(ArtifactAccessDenied):
            self.artifact_vault.get_for_review(artifact_ref=artifact["artifact_ref"],
                assessor_id="academy-assessor",department=department,learner_id="learner",
                review_case_id="assessment-http-01")

    def test_owner_governance_docket_api_is_fgt_only_and_reads_real_records(self):
        body_id=self.institutional_governance.list_bodies(owner_token=self.owner_token)[0]["body_id"]
        self.institutional_governance.appoint_seat(
            owner_token=self.memory_owner_token,seat_id="http-governance-chair",
            body_id=body_id,agent_id="mission-orchestrator",seat_type="chair",
            voting=True,appointment_ref="test:governance-appointment")
        self.institutional_governance.create_docket(
            agent_token=self.agent_tokens["mission-orchestrator"],
            docket_id="http-governance-docket",body_id=body_id,
            title="API governance fixture",question="Does the authenticated projection work?",
            evidence_refs=["test:evidence"])
        with self.request("/api/owner/governance/dockets",
                          headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            self.assertEqual(response.status,200)
            listing=json.loads(response.read())
        self.assertTrue(listing["read_only"])
        self.assertEqual(listing["decision_authority"],"FGT_RESERVED")
        self.assertTrue(any(x["docket_id"]=="http-governance-docket" for x in listing["dockets"]))
        with self.request("/api/owner/governance/dockets/http-governance-docket",
                          headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            self.assertEqual(response.status,200)
            detail=json.loads(response.read())
        self.assertEqual(detail["docket"]["evidence_refs"],["test:evidence"])
        self.assertEqual(detail["attendance"],[])
        with self.assertRaises(HTTPError) as non_fgt_owner:
            self.request("/api/owner/governance/dockets",
                headers={"Authorization":"Bearer "+self.owner_session})
        self.assertEqual(non_fgt_owner.exception.code,403)
        with self.assertRaises(HTTPError) as agent_denied:
            self.request("/api/owner/governance/dockets",
                headers={"Authorization":"Bearer "+self.agent_tokens["mission-orchestrator"]})
        self.assertEqual(agent_denied.exception.code,403)

    def test_governance_lifecycle_is_session_bound_and_fgt_ratified_over_http(self):
        body_id=self.institutional_governance.list_bodies(owner_token=self.owner_token)[0]["body_id"]

        appointments=[
            ("http-gov-author","mission-orchestrator","member"),
            ("http-gov-chair","system-improver","chair"),
            ("http-gov-voter","security-guardian","member"),
        ]
        for seat_id,agent_id,seat_type in appointments:
            with self.request_json("/api/owner/governance/seats/appoint",{
                "seat_id":seat_id,"body_id":body_id,"agent_id":agent_id,
                "seat_type":seat_type,"voting":True,
                "appointment_ref":"test:owner-approved-seat"
            },token=self.memory_owner_token) as response:
                self.assertEqual(json.loads(response.read())["status"],"SEAT_APPOINTED")

        with self.request("/api/agent/governance/seats",
                          headers={"Authorization":"Bearer "+self.agent_tokens["system-improver"]}) as response:
            seats=json.loads(response.read())
        self.assertTrue(any(x["seat_id"]=="http-gov-chair" for x in seats["seats"]))

        with self.request_json("/api/agent/governance/dockets",{
            "docket_id":"http-gov-lifecycle","body_id":body_id,
            "title":"HTTP governance lifecycle","question":"Should this test proposal be ratified?",
            "evidence_refs":["test:docket-evidence"],"impact":"ORDINARY","requires_owner":True
        },token=self.agent_tokens["mission-orchestrator"]) as response:
            self.assertEqual(json.loads(response.read())["status"],"DRAFT_CREATED")

        with self.request("/api/agent/governance/dockets?body_id="+body_id,
                          headers={"Authorization":"Bearer "+self.agent_tokens["security-guardian"]}) as response:
            visible=json.loads(response.read())
        self.assertTrue(any(x["docket_id"]=="http-gov-lifecycle" for x in visible["dockets"]))

        with self.request_json("/api/agent/governance/dockets/convene",{
            "docket_id":"http-gov-lifecycle"
        },token=self.agent_tokens["system-improver"]) as response:
            self.assertEqual(json.loads(response.read())["status"],"CONVENED")

        for agent_id in ("mission-orchestrator","system-improver","security-guardian"):
            with self.request_json("/api/agent/governance/dockets/attend",{
                "docket_id":"http-gov-lifecycle"
            },token=self.agent_tokens[agent_id]) as response:
                self.assertEqual(json.loads(response.read())["status"],"ATTENDANCE_RECORDED")

        with self.request_json("/api/agent/governance/motions",{
            "docket_id":"http-gov-lifecycle","motion_id":"http-gov-motion",
            "text":"Approve the bounded test proposal","evidence_refs":["test:motion-evidence"]
        },token=self.agent_tokens["system-improver"]) as response:
            self.assertEqual(json.loads(response.read())["status"],"MOTION_RECORDED")

        with self.assertRaises(HTTPError) as author_vote:
            self.request_json("/api/agent/governance/votes",{
                "docket_id":"http-gov-lifecycle","motion_id":"http-gov-motion",
                "choice":"FOR","rationale_ref":"test:author-attempt"
            },token=self.agent_tokens["mission-orchestrator"])
        self.assertEqual(author_vote.exception.code,403)

        with self.request_json("/api/agent/governance/votes",{
            "docket_id":"http-gov-lifecycle","motion_id":"http-gov-motion",
            "choice":"FOR","rationale_ref":"test:voter-rationale"
        },token=self.agent_tokens["security-guardian"]) as response:
            self.assertEqual(json.loads(response.read())["status"],"VOTE_RECORDED")

        with self.request("/api/agent/governance/dockets/http-gov-lifecycle",
                          headers={"Authorization":"Bearer "+self.agent_tokens["security-guardian"]}) as response:
            agent_detail=json.loads(response.read())
        self.assertEqual(agent_detail["docket_id"],"http-gov-lifecycle")
        self.assertEqual(agent_detail["motions"][0]["motion_id"],"http-gov-motion")
        self.assertEqual(agent_detail["votes"][0]["choice"],"FOR")
        with self.assertRaises(HTTPError) as unseated_read:
            self.request("/api/agent/governance/dockets?body_id="+body_id,
                headers={"Authorization":"Bearer "+self.agent_tokens["test-agent"]})
        self.assertEqual(unseated_read.exception.code,403)

        with self.request_json("/api/agent/governance/dockets/close",{
            "docket_id":"http-gov-lifecycle","motion_id":"http-gov-motion"
        },token=self.agent_tokens["system-improver"]) as response:
            closure=json.loads(response.read())
        self.assertEqual(closure["outcome"],"APPROVED_PENDING_OWNER")

        with self.request_json("/api/owner/governance/resolutions/ratify",{
            "docket_id":"http-gov-lifecycle","decision":"RATIFY",
            "rationale_ref":"test:FGT-ratification"
        },token=self.memory_owner_token) as response:
            self.assertEqual(json.loads(response.read())["status"],"OWNER_DECISION_RECORDED")

        with self.request("/api/owner/governance/dockets/http-gov-lifecycle",
                          headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            final=json.loads(response.read())
        self.assertEqual(final["resolution"]["outcome"],"RATIFIED")
        self.assertEqual(len(final["attendance"]),3)
        self.assertEqual(final["motions"][0]["votes"][0]["choice"],"FOR")

        with self.assertRaises(HTTPError) as non_fgt_ratification:
            self.request_json("/api/owner/governance/resolutions/ratify",{
                "docket_id":"http-gov-lifecycle","decision":"RATIFY",
                "rationale_ref":"test:wrong-owner"
            },token=self.owner_session)
        self.assertEqual(non_fgt_ratification.exception.code,403)

    def test_business_ventures_division_projection_is_fgt_only_and_non_fabricating(self):
        with self.request("/api/owner/business-ventures/division",
                          headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            projection=json.loads(response.read())
        self.assertTrue(projection["read_only"])
        self.assertEqual(projection["division"]["id"],"wi-business-ventures-revenue")
        self.assertEqual(len(projection["studios"]),6)
        self.assertEqual(len(projection["mission_templates"]),6)
        self.assertTrue(all(x["status"]=="DRAFT_PROPOSAL" and x["budget_eur"]==0
                            for x in projection["mission_templates"]))
        self.assertEqual(projection["active_assignment_count"],0)
        self.assertEqual(projection["default_budget_eur"],0)
        self.assertFalse(projection["customer_contact_enabled"])
        self.assertFalse(projection["spend_enabled"])
        self.assertIn("NO_VERIFIED_REVENUE",projection["revenue_evidence_state"])
        self.assertTrue(all(x["lead_state"]=="VACANT" for x in projection["studios"]))
        with self.assertRaises(HTTPError) as non_fgt:
            self.request("/api/owner/business-ventures/division",
                headers={"Authorization":"Bearer "+self.owner_session})
        self.assertEqual(non_fgt.exception.code,403)
        with self.assertRaises(HTTPError) as agent_denied:
            self.request("/api/owner/business-ventures/division",
                headers={"Authorization":"Bearer "+self.agent_tokens["mission-orchestrator"]})
        self.assertEqual(agent_denied.exception.code,403)

    def test_owner_clearance_inventory_is_authenticated_and_separates_risk(self):
        with self.assertRaises(HTTPError) as unauthenticated:
            urlopen(Request(self.base+"/api/owner/runtime/clearance",method="GET",
                headers={"Origin":self.base}),timeout=3)
        self.assertEqual(unauthenticated.exception.code,401)
        request=Request(self.base+"/api/owner/runtime/clearance",method="GET",
            headers={"Authorization":"Bearer "+self.owner_session,"Origin":self.base})
        with urlopen(request,timeout=3) as response:
            inventory=json.loads(response.read())
        self.assertIn("C0-C5 clearance is an identity ceiling",inventory["model"])
        self.assertIn("R0",inventory["risk_minimum_clearance"])
        self.assertEqual(inventory["default"],"DENY")
        self.assertFalse(inventory["rank_grants_permissions"])

    def test_owner_exact_action_approval_endpoint_returns_one_time_nonce(self):
        from wi.policy import PolicyEngine
        policy=PolicyEngine(self.database,owner_id="owner",
            owner_sessions=self.server.owner_sessions,ledger=self.ledger)
        self.server.runtime_host={"owner_id":"owner","policy":policy}
        payload={
            "approval_ref":"http-exact-approval-1",
            "expires_at":"2099-01-01T00:00:00+00:00",
            "max_amount":"12.50","max_quantity":None,
            "action":{
                "agent_id":"research-agent","mission_id":"mission-exact-1",
                "compartment":"RESEARCH","resource":"research:document",
                "operation":"prepare","risk":"R3","payload":{"document_id":"doc-1"},
                "target_id":"doc-1","scope":"single-document-review",
                "amount":"10.00","quantity":None
            }
        }
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request_json("/api/owner/runtime/action-approvals",payload,token="")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.request_json("/api/owner/runtime/action-approvals",payload,
                               token=self.owner_session) as response:
            approved=json.loads(response.read())
        self.assertEqual(approved["approval_ref"],"http-exact-approval-1")
        self.assertTrue(approved["nonce"])
        self.assertTrue(approved["action_digest"])
        self.assertEqual(approved["approver_id"],"owner")

    def test_owner_http_plan_proposal_and_digest_bound_dispatch(self):
        proposal_payload = {
            "mission_id": "http-plan-1", "objective": "Build an HTTP feature",
            "department": "whetzy",
            "tasks": [{
                "task_id": "http-task-1", "objective": "Implement feature",
                "required_skill": "python", "data_class": "INTERNAL",
                "risk_level": "R1", "acceptance_criteria": ["implementation exists"]
            }]
        }
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request_json("/api/owner/missions/plan/propose", proposal_payload, token="")
        self.assertEqual(unauthenticated.exception.code, 401)
        with self.request_json("/api/owner/missions/plan/propose", proposal_payload,
                               token=self.owner_session) as response:
            proposal = json.loads(response.read())
        self.assertEqual(proposal["status"], "AWAITING_APPROVAL")
        self.knowledge_registry.record_assessment(
            assessment_id="http-plan-python-assessment", learner_id="test-agent",
            skill_id="python", evaluator_id="pilot-reviewer", rubric_version="v1",
            score=0.95, sample_size=5, evidence_ref="assessment:http-plan-python",
            runtime_version="runtime-v1", actor_id="pilot-reviewer")
        with self.assertRaises(HTTPError) as tampered:
            self.request_json("/api/owner/missions/plan/dispatch", {
                "mission_id": "http-plan-1", "plan_digest": "0" * 64,
                "approval_ref": "http-approval-1"
            }, token=self.owner_session)
        self.assertEqual(tampered.exception.code, 403)
        with self.request_json("/api/owner/missions/plan/dispatch", {
            "mission_id": "http-plan-1", "plan_digest": proposal["plan_digest"],
            "approval_ref": "http-approval-1"
        }, token=self.owner_session) as response:
            dispatched = json.loads(response.read())
        self.assertTrue(dispatched["dispatched"])
        self.assertFalse(dispatched["execution_started"])
        self.assertEqual(self.server.runtime_host["scheduler"].get("http-task-1")["status"], "QUEUED")

    def test_owner_controls_bounded_mailbox_processing_lifecycle(self):
        class Lifecycle:
            def __init__(self):
                self.managed_services=[]
            def status(self):
                return {"state":"READY"}
            def attach_managed_service(self,service):
                self.managed_services.append(service)
        class MailboxService:
            max_messages_per_cycle=1
            def __init__(self):
                self.started=0
                self.stopped=0
            def start(self):
                self.started+=1
                return {"state":"RUNNING"}
            def stop(self):
                self.stopped+=1
            def wait_stopped(self,*,timeout_seconds):
                return True
            def status(self):
                return {"state":"STOPPED"}
        lifecycle=Lifecycle()
        service=MailboxService()
        self.server.runtime_host["lifecycle"]=lifecycle
        self.server.runtime_host["mailbox_processing"]=service
        with self.request_json("/api/owner/runtime/mailbox/start",{},token=self.owner_session) as response:
            started=json.loads(response.read())
        self.assertEqual("MAILBOX_PROCESSING_START",started["operation"])
        self.assertEqual(1,service.started)
        self.assertIn(service,lifecycle.managed_services)
        with self.request_json("/api/owner/runtime/mailbox/stop",{},token=self.owner_session) as response:
            stopped=json.loads(response.read())
        self.assertTrue(stopped["shutdown_complete"])
        self.assertEqual(1,service.stopped)

    def test_agent_mailbox_worker_process_one_is_identity_and_lifecycle_gated(self):
        class ReadyLifecycle:
            def status(self):
                return {"state":"READY"}
        class FakeWorker:
            def __init__(self):
                self.calls=0
            def process_one(self):
                self.calls+=1
                return {"agent_id":"mail-recipient","status":"ANSWERED","message_id":"message:processed"}
        worker=FakeWorker()
        self.server.runtime_host["lifecycle"]=ReadyLifecycle()
        self.server.runtime_host["worker_execution_ready"]=True
        self.server.runtime_host["mailbox_workers"]={"mail-recipient":worker}
        with self.assertRaises(HTTPError) as spoofed:
            self.request_json("/api/agent/mailbox/process-one",{},token=self.agent_tokens["mail-sender"])
        self.assertEqual(403,spoofed.exception.code)
        self.assertEqual(0,worker.calls)
        with self.request_json("/api/agent/mailbox/process-one",{},
                               token=self.agent_tokens["mail-recipient"]) as response:
            result=json.loads(response.read())
        self.assertEqual("ANSWERED",result["status"])
        self.assertEqual(1,worker.calls)

    def test_agent_mailbox_worker_process_one_refuses_prepared_host(self):
        class PreparedLifecycle:
            def status(self):
                return {"state":"PREPARED_NOT_STARTED"}
        class FakeWorker:
            def process_one(self):
                raise AssertionError("worker must not run before host READY")
        self.server.runtime_host["lifecycle"]=PreparedLifecycle()
        self.server.runtime_host["worker_execution_ready"]=True
        self.server.runtime_host["mailbox_workers"]={"mail-recipient":FakeWorker()}
        with self.assertRaises(HTTPError) as blocked:
            self.request_json("/api/agent/mailbox/process-one",{},
                              token=self.agent_tokens["mail-recipient"])
        self.assertEqual(503,blocked.exception.code)

    def test_agent_mailbox_http_transitions_require_claim_generation(self):
        with self.request_json("/api/agent/mailbox/send",{
            "recipient_id":"mail-recipient","subject":"Fenced HTTP review",
            "body":"Please inspect the claim boundary.","idempotency_key":"http-fenced-01"
        },token=self.agent_tokens["mail-sender"]) as response:
            sent=json.loads(response.read())
        with self.request_json("/api/agent/mailbox/claim",{},token=self.agent_tokens["mail-recipient"]) as response:
            claimed=json.loads(response.read())
        self.assertEqual(claimed["message_id"],sent["message_id"])
        self.assertIsInstance(claimed["claim_generation"],int)
        self.assertGreater(claimed["claim_generation"],0)
        with self.assertRaises(HTTPError) as missing_generation:
            self.request_json("/api/agent/mailbox/acknowledge",{
                "message_id":sent["message_id"]},token=self.agent_tokens["mail-recipient"])
        self.assertEqual(missing_generation.exception.code,400)
        with self.request_json("/api/agent/mailbox/acknowledge",{
            "message_id":sent["message_id"],"claim_generation":claimed["claim_generation"]
        },token=self.agent_tokens["mail-recipient"]) as response:
            acknowledged=json.loads(response.read())
        self.assertEqual(acknowledged["status"],"READ")
        with self.request_json("/api/agent/mailbox/respond",{
            "message_id":sent["message_id"],"subject":"Reviewed",
            "body":"Claim generation verified.","idempotency_key":"http-fenced-reply",
            "claim_generation":claimed["claim_generation"]
        },token=self.agent_tokens["mail-recipient"]) as response:
            reply=json.loads(response.read())
        self.assertEqual(reply["response_to"],sent["message_id"])

    def test_agent_mailbox_http_rejects_stale_claim_generation_after_reclaim(self):
        with self.request_json("/api/agent/mailbox/send",{
            "recipient_id":"mail-recipient","subject":"Stale HTTP claim",
            "body":"Verify generation fencing.","idempotency_key":"http-stale-claim-01"
        },token=self.agent_tokens["mail-sender"]) as response:
            sent=json.loads(response.read())
        with self.request_json("/api/agent/mailbox/claim",{},token=self.agent_tokens["mail-recipient"]) as response:
            first=json.loads(response.read())
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET lease_until='2000-01-01T00:00:00+00:00' WHERE message_id=?",
                       (sent["message_id"],))
        with self.request_json("/api/agent/mailbox/claim",{},token=self.agent_tokens["mail-recipient"]) as response:
            second=json.loads(response.read())
        self.assertEqual(second["claim_generation"],first["claim_generation"]+1)
        with self.assertRaises(HTTPError) as stale_ack:
            self.request_json("/api/agent/mailbox/acknowledge",{
                "message_id":sent["message_id"],"claim_generation":first["claim_generation"]
            },token=self.agent_tokens["mail-recipient"])
        self.assertEqual(stale_ack.exception.code,400)
        with self.assertRaises(HTTPError) as stale_response:
            self.request_json("/api/agent/mailbox/respond",{
                "message_id":sent["message_id"],"subject":"Stale","body":"Must be rejected",
                "idempotency_key":"http-stale-response-01","claim_generation":first["claim_generation"]
            },token=self.agent_tokens["mail-recipient"])
        self.assertEqual(stale_response.exception.code,400)
        with self.request_json("/api/agent/mailbox/acknowledge",{
            "message_id":sent["message_id"],"claim_generation":second["claim_generation"]
        },token=self.agent_tokens["mail-recipient"]) as response:
            current=json.loads(response.read())
        self.assertEqual(current["status"],"READ")

    def test_agent_mailbox_http_rejects_expired_lease_without_reclaim(self):
        with self.request_json("/api/agent/mailbox/send",{
            "recipient_id":"mail-recipient","subject":"Expired HTTP lease",
            "body":"Expired lease must not mutate state.","idempotency_key":"http-expired-lease-01"
        },token=self.agent_tokens["mail-sender"]) as response:
            sent=json.loads(response.read())
        with self.request_json("/api/agent/mailbox/claim",{},token=self.agent_tokens["mail-recipient"]) as response:
            claim=json.loads(response.read())
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET lease_until='2000-01-01T00:00:00+00:00' WHERE message_id=?",
                       (sent["message_id"],))
        with self.assertRaises(HTTPError) as expired_ack:
            self.request_json("/api/agent/mailbox/acknowledge",{
                "message_id":sent["message_id"],"claim_generation":claim["claim_generation"]
            },token=self.agent_tokens["mail-recipient"])
        self.assertEqual(expired_ack.exception.code,400)
        with sqlite3.connect(self.database) as db:
            state=db.execute("SELECT status,claim_generation FROM agent_messages WHERE message_id=?",
                             (sent["message_id"],)).fetchone()
        self.assertEqual(state,("CLAIMED",claim["claim_generation"]))

    def test_agent_mailbox_http_send_inbox_outbox_and_owner_oversight(self):
        with self.request_json('/api/agent/mailbox/send',{
            'recipient_id':'mail-recipient','subject':'HTTP review',
            'body':'Please inspect this evidence.','idempotency_key':'http-message-1'
        },token=self.agent_tokens['mail-sender']) as response:
            sent=json.loads(response.read())
        self.assertEqual(sent['status'],'QUEUED')
        with self.request('/api/agent/mailbox/outbox',headers={
            'Authorization':'Bearer '+self.agent_tokens['mail-sender']}) as response:
            outbox=json.loads(response.read())
        self.assertEqual(outbox[0]['message_id'],sent['message_id'])
        with self.request('/api/agent/mailbox/inbox',headers={
            'Authorization':'Bearer '+self.agent_tokens['mail-recipient']}) as response:
            inbox=json.loads(response.read())
        self.assertEqual(inbox[0]['body'],'Please inspect this evidence.')
        with self.request('/api/owner/mailbox/outbox',headers={
            'Authorization':'Bearer '+self.owner_session}) as response:
            owner_outbox=json.loads(response.read())
        self.assertEqual(owner_outbox[0]['message_id'],sent['message_id'])
    def test_owner_mailbox_http_oversight_exposes_uncertain_reply_event(self):
        message=self.mailbox.send(sender_token=self.agent_tokens["mail-sender"],
            recipient_id="mail-recipient",subject="Uncertain HTTP fixture",body="Provider boundary",
            idempotency_key="http-owner-uncertain-oversight")
        claim=self.mailbox.claim_next(recipient_token=self.agent_tokens["mail-recipient"])
        self.mailbox.close_uncertain(recipient_token=self.agent_tokens["mail-recipient"],
            message_id=message["message_id"],claim_generation=claim["claim_generation"],
            reason_code="ProviderTimeout")
        with self.request("/api/owner/mailbox/outbox",headers={
            "Authorization":"Bearer "+self.owner_session}) as response:
            rows=json.loads(response.read())
        item=next(row for row in rows if row["message_id"]==message["message_id"])
        self.assertIn("MESSAGE_REPLY_UNCERTAIN",[event["event_type"] for event in item["events"]])

    def test_token_readiness_charter_http_is_fgt_only_and_no_launch(self):
        payload={"name":"HTTP token hypothesis","symbol":"HTTPX",
            "purpose":"Evaluate token necessity for a hypothetical protocol.",
            "token_necessity":"Test whether transferability is required.",
            "alternatives":["NO_TOKEN","subscription","license"],
            "issuer_hypothesis":"No issuer established.",
            "jurisdiction_hypotheses":["EU","Greece"],
            "rights_summary":"No rights granted by this research record.",
            "distribution_model":"NONE"}
        with self.assertRaises(HTTPError) as unauth:
            self.request_json("/api/owner/token-readiness/proposals",payload,token="")
        self.assertEqual(unauth.exception.code,401)
        with self.assertRaises(HTTPError) as wrong_owner:
            self.request_json("/api/owner/token-readiness/proposals",payload,token=self.owner_session)
        self.assertEqual(wrong_owner.exception.code,403)
        with self.request_json("/api/owner/token-readiness/proposals",payload,token=self.memory_owner_token) as response:
            created=json.loads(response.read())
        self.assertEqual(created["status"],"RESEARCH_ONLY")
        self.assertEqual(created["issuance"],"DISABLED")
        with self.request("/api/owner/token-readiness/proposals",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            inventory=json.loads(response.read())
        self.assertEqual(inventory["proposals"][0]["proposal_id"],created["proposal_id"])
        self.assertEqual(inventory["launch"],"DISABLED")

    def test_token_legal_dossier_http_is_owner_gated_and_unassessed(self):
        created=self.token_readiness.create_proposal(owner_session=self.memory_owner_token,
            name="Legal dossier HTTP",symbol="LDH",purpose="Research classification",
            token_necessity="Assess necessity",alternatives=["NO_TOKEN","license"],
            issuer_hypothesis="Unknown",jurisdiction_hypotheses=["EU"],
            rights_summary="No rights",distribution_model="NONE")
        payload={"proposal_id":created["proposal_id"],"jurisdiction_code":"GR",
            "rights_and_functions":"No rights granted; research only.",
            "distribution_assumption":"No distribution planned.",
            "classification_hypothesis":"UNKNOWN","legal_topics":["MICA","TAX"],
            "review_scope":"Qualified counsel review required.",
            "source_evidence_sha256":"d"*64,"as_of_date":"2026-11-25",
            "counsel_identity_ref":None,"counsel_memo_sha256":None}
        with self.assertRaises(HTTPError) as denied:
            self.request_json("/api/owner/token-readiness/legal-dossiers",payload,token=self.owner_session)
        self.assertEqual(denied.exception.code,403)
        with self.request_json("/api/owner/token-readiness/legal-dossiers",payload,token=self.memory_owner_token) as response:
            dossier=json.loads(response.read())
        self.assertEqual("UNASSESSED",dossier["legal_conclusion"])
        with self.request("/api/owner/token-readiness/legal-dossiers?proposal_id="+created["proposal_id"],
            headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            inventory=json.loads(response.read())
        self.assertEqual(dossier["dossier_id"],inventory["legal_dossiers"][0]["dossier_id"])
        self.assertEqual("BLOCKED",inventory["launch_eligibility"])

    def test_token_participation_http_is_voluntary_revocable_and_no_entitlement(self):
        proposal=self.token_readiness.create_proposal(owner_session=self.memory_owner_token,
            name="Participation HTTP",symbol="PTH",purpose="Research participation",
            token_necessity="Evaluate necessity.",alternatives=["NO_TOKEN","license"],
            issuer_hypothesis="Unknown",jurisdiction_hypotheses=["EU"],rights_summary="No rights")
        payload={"proposal_id":proposal["proposal_id"],"interested":True,"scope":"RESEARCH",
            "conflict_disclosure_sha256":"a"*64,"declaration_sha256":"b"*64}
        with self.assertRaises(HTTPError) as excluded:
            self.request_json("/api/agent/token-readiness/participation",payload,
                token=self.agent_tokens["whetzy-token-agent"])
        self.assertEqual(403,excluded.exception.code)
        with self.request_json("/api/agent/token-readiness/participation",payload,
            token=self.agent_tokens["research-agent"]) as response:
            declared=json.loads(response.read())
        self.assertEqual("RECORDED_VOLUNTARY_REVOCABLE",declared["status"])
        self.assertEqual("NONE",declared["token_allocation"])
        with self.request("/api/owner/token-readiness/participation?proposal_id="+proposal["proposal_id"],
            headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            inventory=json.loads(response.read())
        self.assertEqual(declared["declaration_id"],inventory["declarations"][0]["declaration_id"])
        self.assertEqual("NONE",inventory["compensation"])
    def test_token_readiness_review_http_requires_qualified_agent_and_is_not_clearance(self):
        proposal=self.token_readiness.create_proposal(owner_session=self.memory_owner_token,
            name="Review HTTP",symbol="RVH",purpose="Review workflow",
            token_necessity="Assess token necessity.",alternatives=["NO_TOKEN","license"],
            issuer_hypothesis="Unknown",jurisdiction_hypotheses=["EU"],rights_summary="No rights")
        dossier=self.token_readiness.record_legal_dossier(owner_session=self.memory_owner_token,
            proposal_id=proposal["proposal_id"],jurisdiction_code="EU",
            rights_and_functions="No rights; research only.",distribution_assumption="No distribution.",
            classification_hypothesis="UNKNOWN",legal_topics=["MICA"],review_scope="Internal completeness only.",
            source_evidence_sha256="e"*64,as_of_date="2026-11-25")
        with sqlite3.connect(self.database) as db:
            db.execute("BEGIN")
            digest=self.token_readiness_reviews._artifact_digest(
                "LEGAL_DOSSIER",dossier["dossier_id"],db=db)
        payload={"artifact_type":"LEGAL_DOSSIER","artifact_id":dossier["dossier_id"],
            "artifact_sha256":digest,"decision":"COMPLETENESS_CONFIRMED",
            "rationale":"Required dossier fields are present.","review_scope":"Internal completeness only.",
            "conflict_of_interest":False,"conflict_declaration_ref":"conflict:none"}
        with self.assertRaises(HTTPError) as denied:
            self.request_json("/api/agent/token-readiness/reviews",payload,token=self.agent_tokens["memory-agent"])
        self.assertEqual(403,denied.exception.code)
        with self.request_json("/api/agent/token-readiness/reviews",payload,token=self.agent_tokens["legal-reviewer"]) as response:
            result=json.loads(response.read())
        self.assertEqual("INTERNAL_COMPLETENESS_ONLY_NOT_EXTERNAL_CLEARANCE",result["review_status"])
        with self.request("/api/owner/token-readiness/reviews?artifact_id="+dossier["dossier_id"],
            headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            inventory=json.loads(response.read())
        self.assertEqual(result["review_id"],inventory["reviews"][0]["review_id"])
        self.assertEqual("NOT_PROVIDED",inventory["external_legal_clearance"])

    def test_token_contract_spec_http_is_fgt_only_and_not_deployed(self):
        proposal=self.token_readiness.create_proposal(owner_session=self.memory_owner_token,
            name="Contract spec HTTP",symbol="CSH",purpose="Contract specification research",
            token_necessity="Assess token necessity.",alternatives=["NO_TOKEN","license"],
            issuer_hypothesis="Unknown",jurisdiction_hypotheses=["EU"],rights_summary="No rights")
        payload={"proposal_id":proposal["proposal_id"],"spec_version":1,
            "chain_family":"CHAIN_AGNOSTIC","token_standard":"UNDECIDED",
            "upgradeability_model":"No upgrade path selected.",
            "privileged_roles":["DEFAULT_ADMIN_CANDIDATE","PAUSE_GUARDIAN_CANDIDATE"],
            "supply_cap_rule":"Hard cap requirement only.","vesting_rule":"Separate review required.",
            "emergency_controls":"Pause requirements only.","recovery_model":"No signer selected.",
            "threats":["ADMIN_KEY_COMPROMISE","UPGRADE_ABUSE","REENTRANCY","ARITHMETIC_PRECISION","GOVERNANCE_CAPTURE"],
            "invariants":["MAX_SUPPLY_ENFORCED","NO_UNAUTHORIZED_MINT","VESTING_CANNOT_BE_BYPASSED","DECIMAL_PRECISION_BOUNDED","EVENTS_AUDITABLE"],
            "source_spec_sha256":"a"*64,"invariant_test_plan_sha256":"b"*64}
        with self.request_json("/api/owner/token-readiness/contract-specs",payload,token=self.memory_owner_token) as response:
            result=json.loads(response.read())
        self.assertEqual("NOT_COMPILED",result["compilation"])
        self.assertEqual("DISABLED",result["deployment"])
        with self.request("/api/owner/token-readiness/contract-specs?proposal_id="+proposal["proposal_id"],
            headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            inventory=json.loads(response.read())
        self.assertEqual(result["spec_id"],inventory["specifications"][0]["spec_id"])
        self.assertEqual("DISABLED",inventory["signing"])

    def test_tokenomics_scenario_http_is_fgt_only_and_decimal(self):
        proposal=self.token_readiness.create_proposal(owner_session=self.memory_owner_token,
            name="Tokenomics HTTP",symbol="TSC",purpose="Scenario research",
            token_necessity="Test whether any token is necessary.",
            alternatives=["NO_TOKEN","subscription"],issuer_hypothesis="Unknown",
            jurisdiction_hypotheses=["EU"],rights_summary="No rights")
        categories={"FOUNDER_HYPOTHESIS":"40","AGENT_RESERVE_HYPOTHESIS":"20",
            "WI_TREASURY_HYPOTHESIS":"20","UNALLOCATED":"20"}
        vesting={k:{"cliff_months":0,"vesting_months":12,"tge_unlock_percent":"0"} for k in categories}
        payload={"proposal_id":proposal["proposal_id"],"scenario_name":"HTTP illustrative",
            "max_supply":"1000000","decimals":2,"allocation_percentages":categories,
            "vesting_schedule":vesting}
        with self.request_json("/api/owner/token-readiness/tokenomics-scenarios",payload,token=self.memory_owner_token) as response:
            result=json.loads(response.read())
        self.assertEqual("SIMULATION_ONLY_NOT_AWARD",result["status"])
        self.assertEqual("DISABLED",result["issuance"])
        with self.request("/api/owner/token-readiness/tokenomics-scenarios?proposal_id="+proposal["proposal_id"],
            headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            inventory=json.loads(response.read())
        self.assertEqual(result["scenario_id"],inventory["scenarios"][0]["scenario_id"])
        self.assertFalse(inventory["financial_entitlements_created"])

    def test_token_issuer_dossier_http_keeps_whetzy_and_agents_excluded(self):
        created=self.token_readiness.create_proposal(owner_session=self.memory_owner_token,
            name="Issuer separation",symbol="SEP",purpose="Research separation",
            token_necessity="Evaluate legal issuer necessity.",
            alternatives=["NO_TOKEN","license"],issuer_hypothesis="Unknown",
            jurisdiction_hypotheses=["EU"],rights_summary="No rights",distribution_model="NONE")
        payload={"proposal_id":created["proposal_id"],"issuer_type":"NO_ISSUER",
            "accountable_party_ref":"NONE","jurisdiction_code":"EU",
            "governance_model":"No issuer or governance body established.",
            "liability_scope":"No rights or liabilities created.",
            "legal_entity_evidence_sha256":None,"beneficial_ownership_evidence_sha256":None,
            "governance_evidence_sha256":None}
        with self.request_json("/api/owner/token-readiness/issuer-dossiers",payload,token=self.memory_owner_token) as response:
            result=json.loads(response.read())
        self.assertEqual("UNVERIFIED",result["verification_state"])
        self.assertTrue(result["whetzy_excluded"])
        self.assertTrue(result["agent_ownership_disabled"])
        with self.request("/api/owner/token-readiness/issuer-dossiers?proposal_id="+created["proposal_id"],
            headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            inventory=json.loads(response.read())
        self.assertEqual(result["issuer_dossier_id"],inventory["issuer_dossiers"][0]["issuer_dossier_id"])
        self.assertEqual("BLOCKED",inventory["launch_eligibility"])

    def test_token_readiness_rejects_launch_decision_http(self):
        created=self.token_readiness.create_proposal(owner_session=self.memory_owner_token,
            name="No launch",symbol="NOPE",purpose="Research only",
            token_necessity="Assess whether any token is needed.",
            alternatives=["NO_TOKEN","license"],issuer_hypothesis="Unknown",
            jurisdiction_hypotheses=["EU"],rights_summary="No rights",
            distribution_model="NONE")
        with self.assertRaises(HTTPError) as denied:
            self.request_json("/api/owner/token-readiness/decisions",{
                "proposal_id":created["proposal_id"],"decision":"LAUNCH",
                "rationale":"Not permitted","evidence_ref":"c"*64},token=self.memory_owner_token)
        self.assertEqual(denied.exception.code,400)

    def test_owner_model_probe_archives_snapshot_and_exposes_integrity_checked_evidence(self):
        with self.request_json('/api/owner/models/probe',{'probe':'openrouter_public_catalog'},
                               token=self.owner_session) as response:
            result=json.loads(response.read())
        self.assertIn('evidence_id',result['archive'])
        self.assertNotIn('snapshot_content_b64',result)
        self.assertNotIn('access_token',result)
        self.assertNotIn('environment',result)
        self.assertNotIn('arbitrary_nested_data',result)
        self.assertEqual(result['provider'],'OpenRouter')
        with self.request('/api/owner/models/evidence',headers={
            'Authorization':'Bearer '+self.owner_session}) as response:
            evidence=json.loads(response.read())
        self.assertEqual(evidence[0]['snapshot_sha256'],result['snapshot_sha256'])
        with self.request('/api/owner/models/evidence/'+result['archive']['evidence_id'],headers={
            'Authorization':'Bearer '+self.owner_session}) as response:
            snapshot=json.loads(response.read())
        self.assertEqual(snapshot['snapshot_sha256'],result['snapshot_sha256'])

    def test_model_probe_rechecks_owner_session_inside_archive_transaction(self):
        archive = self.model_evidence_archive
        original_record = archive.record_probe
        def revoke_before_record_transaction(**kwargs):
            self.server.owner_sessions.revoke(kwargs["owner_session"])
            return original_record(**kwargs)
        archive.record_probe = revoke_before_record_transaction
        with self.assertRaises(HTTPError) as revoked:
            self.request_json("/api/owner/models/probe",
                {"probe": "openrouter_public_catalog"}, token=self.owner_session)
        self.assertEqual(revoked.exception.code, 401)
        archive.record_probe = original_record
        self.assertEqual(archive.list_evidence(owner_id="owner"), [])

        read_token = self.server.owner_sessions.issue()
        import base64
        raw = b'{"data":[]}'
        digest = hashlib.sha256(raw).hexdigest()
        recorded = archive.record_probe(owner_id="owner",
            probe_name="openrouter_public_catalog", result={
                "source": "https://openrouter.ai/api/v1/models",
                "observed_at": "2026-11-25T00:00:00+00:00",
                "snapshot_sha256": digest,
                "snapshot_content_b64": base64.b64encode(raw).decode("ascii"),
            })
        original_get = archive.get_snapshot
        def revoke_before_snapshot_transaction(**kwargs):
            self.server.owner_sessions.revoke(kwargs["owner_session"])
            return original_get(**kwargs)
        archive.get_snapshot = revoke_before_snapshot_transaction
        with self.assertRaises(HTTPError) as revoked_read:
            self.request("/api/owner/models/evidence/" + recorded["evidence_id"],
                headers={"Authorization": "Bearer " + read_token})
        self.assertEqual(revoked_read.exception.code, 401)
        with sqlite3.connect(self.database) as db:
            reads = db.execute("SELECT COUNT(*) FROM ledger_events WHERE event_type='model.probe_snapshot_read'").fetchone()[0]
        self.assertEqual(reads, 0)

    def test_owner_resource_budget_summary_http_is_authenticated_and_aggregated(self):
        self.resource_budgets.set_limit(owner_id='owner',dimension='tool',
            scope_id='web-search',period='2026-11-25',max_units=20)
        self.resource_budgets.reserve_auxiliary(request_id='http-budget-1',actor_id='mail-sender',
            dimension='tool',scope_id='web-search',correlation_id='task-http',
            period='2026-11-25',estimated_units=8)
        with self.request('/api/owner/resource-budgets/summary',headers={
            'Authorization':'Bearer '+self.owner_session}) as response:
            result=json.loads(response.read())
        self.assertEqual(result['scope_count'],2)
        web_search_scope = next(scope for scope in result['auxiliary_scopes']
                                if scope['scope_id'] == 'web-search')
        self.assertEqual(web_search_scope['dimension'],'tool')
        self.assertEqual(web_search_scope['outstanding_units'],8)
        with self.assertRaises(HTTPError) as denied:
            self.request('/api/owner/resource-budgets/summary')
        self.assertEqual(denied.exception.code,401)

    def test_sensitive_read_apis_require_owner_and_deny_agent_principals(self) -> None:
        protected = [
            "/api/whetzy/summary", "/api/whetzy/proposals", "/api/whetzy/integration-status",
            "/api/institution/roadmap", "/api/institution/departments", "/api/operations/plans",
            "/api/ventures", "/api/research/summary", "/api/research/providers/status",
            "/api/providers/status", "/api/academy/competency-audit", "/api/wallet/readiness",
            "/api/learning/summary", "/api/coordination/summary", "/api/runtime/resources",
            "/api/runtime/status", "/api/runtime/runs", "/api/office-layout",
            "/api/agents/test-agent/events", "/api/presence", "/api/events",
            "/api/agents", "/api/tasks", "/api/missions",
        ]
        for path in protected:
            with self.subTest(path=path):
                with self.assertRaises(HTTPError) as unauthenticated:
                    self.request(path)
                self.assertEqual(unauthenticated.exception.code, 401)
                with self.assertRaises(HTTPError) as agent_denied:
                    self.request(path,headers={"Authorization":"Bearer "+self.agent_tokens["mail-sender"]})
                self.assertEqual(agent_denied.exception.code, 403)
                with self.request(path,headers={"Authorization":"Bearer "+self.owner_session}) as response:
                    self.assertEqual(response.status,200)

    def test_health_reports_controlled_local_runtime_state(self) -> None:
        with self.request("/api/health") as response:
            data = json.loads(response.read())
        self.assertEqual(data["status"], "controlled_local")
        self.assertEqual(data["owner_mutations"], "authenticated_only")
        self.assertEqual(data["runtime"], "not_started")
        self.assertTrue(data["history_chain_valid"])

    def test_agents_endpoint_returns_registered_profile(self) -> None:
        with self.request("/api/agents",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            agents = json.loads(response.read())
        self.assertEqual(len(agents), 1)
        self.assertEqual(agents[0]["id"], "test-agent")
        self.assertEqual(agents[0]["runtime"], "runtime-v1")
        self.assertEqual(agents[0]["metadata"]["avatar"]["asset_id"], "avatar-test")
        self.assertEqual(agents[0]["metadata"]["mentorship"]["role_mentor"], "WI")
        self.assertEqual(agents[0]["metadata_version"], 1)

    def test_agent_history_endpoint_returns_matching_events_without_payload(self) -> None:
        with self.request("/api/agents/test-agent/events",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            events = json.loads(response.read())
        self.assertTrue(any(event["type"] == "test.evidence.recorded" for event in events))
        self.assertNotIn("payload", events[0])

    def test_owner_memory_index_review_and_agent_retrieval_http(self):
        import hashlib
        self.contexts.publish_authenticated(owner_sessions=self.memory_owner_sessions,owner_session=self.memory_owner_token,context_ref="ctx:http-memory",
            department="research",compartment="PUBLIC",data_class="PUBLIC",
            allowed_agents=["memory-agent"],source_ref="source:http-memory",
            source_hash=hashlib.sha256(b"http-memory").hexdigest(),
            provenance={"source_kind":"test_fixture"},content="HTTP memory evidence")
        with self.request_json("/api/owner/memory/index",{
            "memory_id":"memory-http","memory_type":"SEMANTIC","author_agent_id":"memory-agent",
            "department":"research","compartment":"PUBLIC","context_ref":"ctx:http-memory",
            "confidence":0.9,"claim_kind":"FACT"
        },token=self.memory_owner_token) as response:
            indexed=json.loads(response.read())
        self.assertEqual(indexed["state"],"PENDING_REVIEW")
        with self.request("/api/owner/memory/review-queue",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            queue=json.loads(response.read())
        self.assertEqual(queue[0]["memory_id"],"memory-http")
        with self.request("/api/agent/memory?department=research&compartment=PUBLIC",headers={
            "Authorization":"Bearer "+self.agent_tokens["memory-agent"]}) as response:
            before=json.loads(response.read())
        self.assertEqual(before["items"],[])
        with self.request_json("/api/owner/memory/review",{
            "memory_id":"memory-http","decision":"APPROVE","reason_ref":"owner-review:http-memory"
        },token=self.memory_owner_token) as response:
            reviewed=json.loads(response.read())
        self.assertEqual(reviewed["state"],"APPROVED")
        with self.request("/api/agent/memory?department=research&compartment=PUBLIC",headers={
            "Authorization":"Bearer "+self.agent_tokens["memory-agent"]}) as response:
            after=json.loads(response.read())
        self.assertEqual(after["count"],1)
        self.assertFalse(after["instruction_authority"])
        self.assertEqual(after["items"][0]["trust"],"UNTRUSTED_EVIDENCE")
        with self.request("/api/owner/memory/records/memory-http/export",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            exported=json.loads(response.read())
        self.assertEqual(exported["content_record"]["content"],"HTTP memory evidence")
        with self.request_json("/api/owner/memory/revoke",{
            "memory_id":"memory-http","reason_code":"owner_revoke"
        },token=self.memory_owner_token) as response:
            revoked=json.loads(response.read())
        self.assertTrue(revoked["retrieval_disabled"])
        with self.request("/api/agent/memory?department=research&compartment=PUBLIC",headers={
            "Authorization":"Bearer "+self.agent_tokens["memory-agent"]}) as response:
            after_revoke=json.loads(response.read())
        self.assertEqual(after_revoke["items"],[])

    def test_owner_memory_and_evolution_projections_are_owner_authenticated(self):
        for path in ("/api/owner/memory/summary","/api/owner/memory/records","/api/owner/profiles",
                     "/api/owner/skill-candidates","/api/owner/reflections"):
            with self.request(path,headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
                self.assertEqual(response.status,200)
        with self.assertRaises(HTTPError) as denied:
            self.request("/api/owner/profiles",headers={
                "Authorization":"Bearer "+self.agent_tokens["memory-agent"]})
        self.assertEqual(denied.exception.code,403)

    def test_academy_curriculum_enrollment_and_progress_are_session_bound(self):
        with self.request("/api/owner/academy/summary",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            summary=json.loads(response.read())
        with self.request("/api/agent/academy/curricula",headers={
            "Authorization":"Bearer "+self.agent_tokens["memory-agent"]}) as response:
            courses=json.loads(response.read())
        with sqlite3.connect(self.database) as db:
            curriculum_versions=db.execute(
                "SELECT COUNT(*) FROM academy_curriculum_versions").fetchone()[0]
        self.assertEqual(summary["curricula"],curriculum_versions)
        self.assertEqual(len(courses),4)
        self.assertIn("WI-FOUNDATIONS",{item["curriculum_id"] for item in courses})
        with self.request_json("/api/agent/academy/enroll",{
            "enrollment_id":"http-enrollment-1","curriculum_id":"WI-FOUNDATIONS","version":1
        },token=self.agent_tokens["memory-agent"]) as response:
            enrolled=json.loads(response.read())
        self.assertEqual(enrolled["state"],"ENROLLED")
        with self.request("/api/agent/academy/progress",headers={
            "Authorization":"Bearer "+self.agent_tokens["memory-agent"]}) as response:
            progress=json.loads(response.read())
        self.assertEqual(progress["enrollments"][0]["enrollment_id"],"http-enrollment-1")
        with self.request("/api/owner/academy/enrollments",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            owner_enrollments=json.loads(response.read())
        self.assertEqual(owner_enrollments[0]["agent_id"],"memory-agent")

    def test_evolution_evaluator_status_is_owner_only_and_execution_fails_closed(self):
        with self.request("/api/owner/evolution/evaluator",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            status=json.loads(response.read())
        self.assertFalse(status["execution_enabled"])
        self.assertEqual(status["default_state"],"UNAVAILABLE")
        with self.assertRaises(HTTPError) as unavailable:
            self.request_json("/api/owner/evolution/evaluate",{
                "evaluation_id":"eval-http","candidate_id":"missing"
            },token=self.memory_owner_token)
        self.assertEqual(unavailable.exception.code,503)

    def test_evolution_evaluator_http_status_never_serializes_adapter_secrets(self):
        class SecretBearingSandbox:
            def preflight(self,limits):
                return {"network_access":False,"filesystem_scope":"temporary_scratch",
                    "process_limit":1,"memory_limit_mb":256,"cpu_seconds":5,"wall_seconds":20,
                    "isolation_provider":"wasmtime","deterministic":True,
                    "access_token":"AXIOM_HTTP_SENTINEL_TOKEN",
                    "environment":{"SECRET":"AXIOM_HTTP_SENTINEL_ENV"},
                    "internal_adapter_object":{"private":True}}
            def verify_attestation(self,attestation):
                return True
            def run_candidate(self,**kwargs):
                raise AssertionError("Status inspection must not execute a candidate")

        self.evolution_evaluator.sandbox_adapter=SecretBearingSandbox()
        with self.request("/api/owner/evolution/evaluator",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            body=response.read().decode("utf-8")
            status=json.loads(body)
        self.assertTrue(status["execution_enabled"])
        self.assertEqual(status["preflight_attestation"],{
            "network_access":False,"filesystem_scope":"temporary_scratch",
            "process_limit":1,"memory_limit_mb":256,"cpu_seconds":5,"wall_seconds":20,
            "isolation_provider":"wasmtime","deterministic":True})
        self.assertNotIn("AXIOM_HTTP_SENTINEL_TOKEN",body)
        self.assertNotIn("AXIOM_HTTP_SENTINEL_ENV",body)
        self.assertNotIn("internal_adapter_object",body)

    def test_agent_skill_candidate_submission_is_session_bound(self):
        with self.request_json("/api/agent/skill-candidates/propose",{
            "candidate_id":"analysis-candidate-1","skill_id":"analysis",
            "content":{"procedure":["inspect source","record evidence"]},
            "rationale":"Improve source review procedure","risk_class":"R1",
            "evidence_refs":["mission:review-1"]
        },token=self.agent_tokens["memory-agent"]) as response:
            result=json.loads(response.read())
        self.assertEqual(result["state"],"PROPOSED")
        self.assertFalse(result["promotion_performed"])
        with self.request("/api/owner/skill-candidates",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            rows=json.loads(response.read())
        self.assertEqual(rows[0]["candidate_id"],"analysis-candidate-1")

    def test_office_layout_is_versioned_json(self) -> None:
        with self.request("/api/office-layout",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            layout = json.loads(response.read())
        self.assertEqual(layout["schema_version"], "1.0.0")
        self.assertEqual(set(layout["floors"]), {"whetzy", "financial", "core"})
        self.assertGreaterEqual(len(layout["floors"]["whetzy"]["rooms"]), 6)


    def test_presence_endpoint_uses_latest_explicit_location_event(self) -> None:
        self.ledger.append(
            actor_id="test-agent",
            actor_version="model:test",
            domain="whetzy",
            event_type="agent.location.changed",
            aggregate_id="test-agent",
            correlation_id="test-agent",
            payload={"schema_version": "1.0.0", "session_ref": "session:test-2", "location_id": "quality",
                     "floor_id": "whetzy", "status": "REVIEWING", "mission_id": "mission:review"},
        )
        with self.request("/api/presence",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            presence = json.loads(response.read())
        self.assertEqual(len(presence), 1)
        self.assertEqual(presence[0]["agent_id"], "test-agent")
        self.assertEqual(presence[0]["location_id"], "quality")
        self.assertEqual(presence[0]["status"], "REVIEWING")

    def test_quant_workbench_and_assets_are_served(self) -> None:
        with self.request("/quant-lab.html") as response:
            html = response.read().decode("utf-8")
        self.assertIn("Research Workbench", html)
        self.assertIn("/quant-lab.js", html)
        with self.request("/quant-lab.js") as response:
            script = response.read().decode("utf-8")
        self.assertIn("parseDataset", script)
        with self.request("/quant-lab.css") as response:
            css = response.read().decode("utf-8")
        self.assertIn("--bg:", css)

    def test_all_shipped_frontend_javascript_entrypoints_are_served(self):
        for asset in ("app.js","office-3d.js","wealth-capital.js"):
            with self.subTest(asset=asset):
                with self.request("/"+asset) as response:
                    self.assertEqual(response.status,200)
                    self.assertEqual(response.getheader("Content-Type"),"text/javascript; charset=utf-8")
                    self.assertGreater(len(response.read()),0)

    def test_static_headquarters_is_served(self) -> None:
        with self.request("/") as response:
            html = response.read().decode("utf-8")
        self.assertIn("WI Headquarters", html)
        self.assertIn("/app.js", html)
        self.assertIn("Executive inbox", html)
        self.assertIn("owner-exec-status", html)
        self.assertIn("owner-whetzy-status", html)
        self.assertIn("owner-whetzy-detail", html)
        with self.request("/app.js") as response:
            script = response.read().decode("utf-8")
        self.assertIn("/api/owner/session", script)
        self.assertIn("/api/executive/summary", script)
        self.assertIn("/api/owner/coordination/acknowledge", script)
        self.assertIn("/api/owner/coordination/process", script)
        self.assertIn("owner-process-message", script)
        self.assertIn("/api/owner/runtime/supervise", script)
        self.assertIn("/api/owner/runtime/workers/start", script)
        self.assertIn("/api/owner/runtime/operations/start", script)
        self.assertIn("/api/owner/runtime/mailbox/start", script)
        self.assertIn("owner-mailbox-start", (Path(__file__).resolve().parents[1] / "ui" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("owner-runtime-start", (Path(__file__).resolve().parents[1] / "ui" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("owner-supervisor-tick", script)
        self.assertIn("/api/runtime/resources", script)
        self.assertIn('Authorization:"Bearer "+ownerToken', script)
        self.assertIn("OWNER SESSION REQUIRED", script)
        self.assertIn("runtime-resource-line", script)
        with self.request("/style.css") as response:
            css = response.read().decode("utf-8")
        self.assertIn(".owner-executive-strip", css)


    def test_runtime_resource_endpoint_is_read_only_and_path_safe(self) -> None:
        with self.request("/api/runtime/resources",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            resources = json.loads(response.read())
        self.assertIn("cpu", resources)
        self.assertIn("memory", resources)
        self.assertIn("disk", resources)
        self.assertFalse(resources["sensitive_paths_exposed"])
        self.assertIsNone(resources["cpu"]["utilization_percent"])

    def test_task_queue_endpoint_is_sanitized_and_handles_empty_queue(self) -> None:
        with self.request("/api/tasks",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            tasks = json.loads(response.read())
        self.assertEqual(tasks, [])


    def test_whetzy_stewardship_endpoints_are_read_only_and_empty_by_default(self) -> None:
        with self.request("/api/whetzy/summary",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            summary = json.loads(response.read())
        self.assertEqual(summary["total"], 0)
        self.assertEqual(summary["awaiting_owner_decision"], 0)
        with self.request("/api/whetzy/proposals",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            self.assertEqual(json.loads(response.read()), [])


    def test_coordination_summary_reports_transport_not_attached(self) -> None:
        with self.request("/api/coordination/summary",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            summary = json.loads(response.read())
        self.assertEqual(summary["service"], "AVAILABLE_IN_CODE")
        self.assertEqual(summary["transport"], "NOT_ATTACHED")
        self.assertEqual(summary["messages"], 0)

    def test_owner_can_queue_authenticated_message_to_registered_agent(self) -> None:
        body=json.dumps({"recipient_id":"test-agent","subject":"Audit lesson plan","body":"Please prepare an evidence review","priority":"HIGH"}).encode()
        request=Request(self.base+"/api/owner/coordination/messages",data=body,method="POST",
            headers={"Authorization":"Bearer "+self.owner_session,"Content-Type":"application/json","Origin":self.base})
        with urlopen(request,timeout=3) as response:
            sent=json.loads(response.read())
        thread_request=Request(self.base+"/api/owner/coordination/thread/"+sent["correlation_id"],
            headers={"Authorization":"Bearer "+self.owner_session})
        with urlopen(thread_request,timeout=3) as response:
            thread=json.loads(response.read())
        self.assertEqual(sent["status"],"UNREAD")
        self.assertEqual(thread[0]["recipient_id"],"test-agent")
        self.assertEqual(thread[0]["body"],"Please prepare an evidence review")

    def test_owner_message_api_rejects_missing_authentication(self) -> None:
        body=json.dumps({"recipient_id":"test-agent","subject":"x","body":"y"}).encode()
        request=Request(self.base+"/api/owner/coordination/messages",data=body,method="POST",
            headers={"Content-Type":"application/json","Origin":self.base})
        with self.assertRaises(HTTPError) as error:
            urlopen(request,timeout=3)
        self.assertEqual(error.exception.code,401)

    def test_learning_memory_summary_endpoint(self) -> None:
        with self.request("/api/learning/summary",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            summary=json.loads(response.read())
        self.assertEqual(summary["proposals"],0)
        self.assertEqual(summary["active_memory_versions"],0)

    def test_public_research_search_requires_owner_authentication(self) -> None:
        body=json.dumps({"query":"public research"}).encode()
        request=Request(self.base+"/api/owner/research/search",data=body,method="POST",
            headers={"Content-Type":"application/json","Origin":self.base})
        with self.assertRaises(HTTPError) as error:
            urlopen(request,timeout=3)
        self.assertEqual(error.exception.code,401)

    def test_runtime_supervision_is_blocked_until_host_lifecycle_is_ready(self) -> None:
        class PreparedLifecycle:
            def status(self):
                return {"state":"PREPARED_NOT_STARTED"}

        class NeverRunSupervisor:
            def __init__(self):
                self.calls=0
            def run_once(self, **kwargs):
                self.calls+=1
                return {"status":"COMPLETED"}

        supervisor=NeverRunSupervisor()
        self.server.runtime_host["lifecycle"]=PreparedLifecycle()
        self.server.runtime_host["supervisor"]=supervisor
        with self.assertRaises(HTTPError) as blocked:
            self.request_json("/api/owner/runtime/supervise",
                {"request_id":"must-not-run-before-ready","max_agents":1},
                token=self.memory_owner_token)
        self.assertEqual(blocked.exception.code,503)
        self.assertEqual(supervisor.calls,0)

    def test_runtime_status_is_explicitly_inactive_without_host_adapter(self) -> None:
        with self.request("/api/runtime/status",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            status = json.loads(response.read())
        self.assertEqual(status["kernel"], "AVAILABLE_IN_CODE")
        self.assertEqual(status["executor"], "PREPARED_HOST_ATTACHED")
        self.assertEqual(status["live_model_adapters"], 0)
        self.assertFalse(status["execution_enabled"])
        with self.request("/api/runtime/runs",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            self.assertEqual(json.loads(response.read()), [])


    def test_operations_and_research_read_only_endpoints(self) -> None:
        with self.request("/api/institution/departments",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            inventory=json.loads(response.read())
        self.assertGreaterEqual(inventory["total"],15)
        with self.request("/api/operations/plans",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            self.assertEqual(json.loads(response.read()),[])
        with self.request("/api/ventures",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            self.assertEqual(json.loads(response.read()),[])
        with self.request("/api/research/summary",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            summary=json.loads(response.read())
        self.assertEqual(summary["web_fetcher"],"NOT_CONFIGURED")
        self.assertFalse(summary["automatic_memory_ingestion"])

    def test_executive_summary_requires_and_accepts_durable_owner_session(self):
        with self.assertRaises(HTTPError) as raised:
            self.request("/api/executive/summary")
        self.assertEqual(raised.exception.code, 401)
        with self.request("/api/executive/summary", headers={"Authorization": "Bearer " + self.owner_session}) as response:
            summary = json.loads(response.read())
        self.assertTrue(summary["authenticated"])
        self.assertEqual(summary["owner_id"], "owner")
        self.assertIn("coordination", summary)
        self.assertEqual(summary["whetzy_integration"]["status"], "not_connected")
        self.assertEqual(summary["whetzy_integration"]["effective_autonomy_level"], 1)
        self.assertFalse(summary["whetzy_integration"]["current_connectivity_verified"])
        self.assertIsNone(summary["whetzy_integration"]["business_metrics"])

    def test_owner_coordination_acknowledgement_requires_verified_session(self):
        self.coordination.send(token=self.owner_session, message_id="msg-session-1",
            recipient_id="owner", message_type="MESSAGE", priority="NORMAL",
            subject="Status", body="Agent report", correlation_id="thread-session-1")
        payload = json.dumps({"message_id": "msg-session-1"}).encode("utf-8")
        request = Request(self.base + "/api/owner/coordination/acknowledge", data=payload,
            method="POST", headers={"Authorization": "Bearer " + self.owner_session,
            "Content-Type": "application/json","Origin":self.base})
        with urlopen(request, timeout=3) as response:
            result = json.loads(response.read())
        self.assertEqual(result["status"], "ACKNOWLEDGED")

    def test_revoked_session_is_denied_by_mission_control(self):
        token = self.server.owner_sessions.issue()
        self.server.owner_sessions.revoke(token)
        with self.assertRaises(HTTPError) as raised:
            self.request("/api/executive/summary", headers={"Authorization": "Bearer " + token})
        self.assertEqual(raised.exception.code, 401)
    def test_owner_bootstrap_exchanges_static_credential_for_revocable_session(self):
        old_token = os.environ.get("WI_OWNER_ACCESS_TOKEN")
        old_owner = os.environ.get("WI_OWNER_ID")
        os.environ["WI_OWNER_ACCESS_TOKEN"] = "bootstrap-owner-credential-for-tests-32-bytes"
        os.environ["WI_OWNER_ID"] = "owner"
        try:
            request = Request(self.base + "/api/owner/session", data=b"{}", method="POST",
                headers={"Authorization": "Bearer bootstrap-owner-credential-for-tests-32-bytes",
                         "Content-Type": "application/json","Origin":self.base})
            with urlopen(request, timeout=3) as response:
                issued = json.loads(response.read())
            identity = self.server.owner_sessions.verify(issued["access_token"])
            self.assertEqual(identity.owner_id, "owner")
            self.assertEqual(issued["token_type"], "Bearer")
        finally:
            if old_token is None: os.environ.pop("WI_OWNER_ACCESS_TOKEN", None)
            else: os.environ["WI_OWNER_ACCESS_TOKEN"] = old_token
            if old_owner is None: os.environ.pop("WI_OWNER_ID", None)
            else: os.environ["WI_OWNER_ID"] = old_owner
    def test_agent_academy_permission_failure_returns_403_not_400(self):
        payload={"agent_id":"memory-agent","department":"research",
            "evidence_refs":["evidence:untrusted"],"dimensions":{},"integrity_flags":[]}
        with self.assertRaises(HTTPError) as raised:
            self.request_json("/api/agent/academy/merit/assess",payload,
                token=self.agent_tokens["research-agent"])
        self.assertEqual(raised.exception.code,403)

    def test_owner_post_requires_same_origin_even_with_valid_session(self):
        body=json.dumps({"recipient_id":"test-agent","subject":"x","body":"y"}).encode()
        for headers in (
            {"Authorization":"Bearer "+self.owner_session,"Content-Type":"application/json"},
            {"Authorization":"Bearer "+self.owner_session,"Content-Type":"application/json","Origin":"http://attacker.example"},
        ):
            request=Request(self.base+"/api/owner/coordination/messages",data=body,method="POST",headers=headers)
            with self.assertRaises(HTTPError) as raised:
                urlopen(request,timeout=3)
            self.assertEqual(raised.exception.code,403)

    def test_bootstrap_bearer_cannot_authenticate_protected_owner_read(self):
        old_token=os.environ.get("WI_OWNER_ACCESS_TOKEN")
        old_owner=os.environ.get("WI_OWNER_ID")
        os.environ["WI_OWNER_ACCESS_TOKEN"]="bootstrap-owner-credential-that-is-not-a-session"
        os.environ["WI_OWNER_ID"]="FGT"
        try:
            with self.assertRaises(HTTPError) as raised:
                self.request("/api/owner/academy/summary",headers={
                    "Authorization":"Bearer bootstrap-owner-credential-that-is-not-a-session","Origin":self.base})
            self.assertEqual(raised.exception.code,401)
        finally:
            if old_token is None: os.environ.pop("WI_OWNER_ACCESS_TOKEN",None)
            else: os.environ["WI_OWNER_ACCESS_TOKEN"]=old_token
            if old_owner is None: os.environ.pop("WI_OWNER_ID",None)
            else: os.environ["WI_OWNER_ID"]=old_owner

    def test_runtime_start_endpoint_requires_attached_lifecycle_and_owner(self):
        class Lifecycle:
            def __init__(self): self.started=False
            def start(self):
                self.started=True
                return {"state":"READY","ready":True}
        lifecycle=Lifecycle()
        self.server.runtime_host={"lifecycle":lifecycle,"owner_id":"owner"}
        body=json.dumps({}).encode()
        request=Request(self.base+"/api/owner/runtime/start",data=body,method="POST",
            headers={"Authorization":"Bearer "+self.owner_session,"Content-Type":"application/json","Origin":self.base})
        with urlopen(request,timeout=3) as response:
            result=json.loads(response.read())
        self.assertTrue(lifecycle.started)
        self.assertEqual(result["operation"],"START")
        self.assertFalse(result["workers_started"])
        self.assertFalse(result["providers_called"])

    def test_runtime_stop_endpoint_reports_incomplete_drain_as_503(self):
        class Lifecycle:
            def shutdown(self,*,timeout_seconds):
                return {"state":"STOPPING","active_ticks":1,"shutdown_requested":True}
        self.server.runtime_host={"lifecycle":Lifecycle(),"owner_id":"owner"}
        body=json.dumps({"timeout_seconds":0}).encode()
        request=Request(self.base+"/api/owner/runtime/stop",data=body,method="POST",
            headers={"Authorization":"Bearer "+self.owner_session,"Content-Type":"application/json","Origin":self.base})
        with self.assertRaises(HTTPError) as raised:
            urlopen(request,timeout=3)
        self.assertEqual(raised.exception.code,503)
        result=json.loads(raised.exception.read())
        self.assertFalse(result["shutdown_complete"])
        self.assertEqual(result["status"]["state"],"STOPPING")

    def test_owner_can_explicitly_start_and_stop_bounded_worker_pool(self):
        class Lifecycle:
            managed_services=[]
            def status(self): return {"state":"READY"}
        class Worker:
            def __init__(self): self.started=False; self.stopped=False
            def start(self,*,max_tasks_per_agent):
                self.started=True
                return {"supervisor":"RUNNING","max_tasks_per_agent":max_tasks_per_agent}
            def stop(self): self.stopped=True
            def wait_stopped(self,*,timeout_seconds): return self.stopped
            def status(self): return {"supervisor":"STOPPED" if self.stopped else "RUNNING","active_workers":0}
        lifecycle=Lifecycle(); worker=Worker()
        self.server.runtime_host={"lifecycle":lifecycle,"worker_supervisor":worker,
            "worker_execution_ready":True,"owner_id":"owner"}
        with self.request_json("/api/owner/runtime/workers/start",{"max_tasks_per_agent":2},
            token=self.owner_session) as response:
            started=json.loads(response.read())
        self.assertTrue(worker.started)
        self.assertEqual(started["max_tasks_per_agent"],2)
        with self.request_json("/api/owner/runtime/workers/stop",{"timeout_seconds":1},
            token=self.owner_session) as response:
            stopped=json.loads(response.read())
        self.assertTrue(worker.stopped)
        self.assertTrue(stopped["shutdown_complete"])

    def test_owner_operations_supervisor_is_registered_before_start(self):
        class Lifecycle:
            def __init__(self): self.managed_services=[]
            def status(self): return {"state":"READY"}
            def attach_managed_service(self,service): self.managed_services.append(service)
        class Operations:
            def __init__(self): self.started=False
            def start(self):
                self.started=True
                return {"state":"RUNNING"}
            def stop(self): return {"state":"STOPPED"}
            def wait_stopped(self,*,timeout_seconds): return True
            def status(self): return {"state":"STOPPED" if not self.started else "RUNNING"}
        lifecycle=Lifecycle(); operations=Operations()
        self.server.runtime_host={"lifecycle":lifecycle,"operations":operations,"owner_id":"owner"}
        with self.request_json("/api/owner/runtime/operations/start",{},token=self.owner_session) as response:
            started=json.loads(response.read())
        self.assertEqual(lifecycle.managed_services,[operations])
        self.assertTrue(operations.started)
        self.assertEqual(started["operation"],"OPERATIONS_START")
        with self.request_json("/api/owner/runtime/operations/stop",{"timeout_seconds":1},
            token=self.owner_session) as response:
            stopped=json.loads(response.read())
        self.assertTrue(stopped["shutdown_complete"])

    def test_runtime_start_rejects_agent_principal(self):
        self.server.runtime_host={"lifecycle":object(),"owner_id":"owner"}
        body=json.dumps({}).encode()
        request=Request(self.base+"/api/owner/runtime/start",data=body,method="POST",
            headers={"Authorization":"Bearer "+self.agent_tokens["research-agent"],
                     "Content-Type":"application/json","Origin":self.base})
        with self.assertRaises(HTTPError) as raised:
            urlopen(request,timeout=3)
        self.assertEqual(raised.exception.code,403)

    def test_owner_runtime_lifecycle_responses_never_serialize_component_secrets(self):
        secret="runtime-component-secret-must-not-leak"
        class Lifecycle:
            def __init__(self): self.managed_services=[]
            def status(self): return {"state":"READY","access_token":secret}
            def start(self): return {"state":"READY","access_token":secret}
            def shutdown(self,*,timeout_seconds): return {"state":"STOPPED","access_token":secret}
            def attach_managed_service(self,service): self.managed_services.append(service)
        class Worker:
            def start(self,*,max_tasks_per_agent):
                return {"supervisor":"RUNNING","active_workers":0,"access_token":secret}
            def stop(self): pass
            def wait_stopped(self,*,timeout_seconds): return True
            def status(self):
                return {"supervisor":"STOPPED","active_workers":0,"access_token":secret}
        class Operations:
            def start(self): return {"state":"RUNNING","access_token":secret}
            def stop(self): pass
            def wait_stopped(self,*,timeout_seconds): return True
            def status(self): return {"state":"STOPPED","access_token":secret}
        class Mailbox:
            max_messages_per_cycle=5
            def start(self):
                return {"state":"RUNNING","worker_count":1,"access_token":secret}
            def stop(self): pass
            def wait_stopped(self,*,timeout_seconds): return True
            def status(self):
                return {"state":"STOPPED","worker_count":1,"access_token":secret}

        lifecycle=Lifecycle()
        self.server.runtime_host={"lifecycle":lifecycle,"worker_supervisor":Worker(),
            "worker_execution_ready":True,"operations":Operations(),
            "mailbox_processing":Mailbox(),"owner_id":"owner"}
        requests=[
            ("/api/owner/runtime/start",{},"START","READY"),
            ("/api/owner/runtime/workers/start",{"max_tasks_per_agent":2},"WORKERS_START","RUNNING"),
            ("/api/owner/runtime/workers/stop",{"timeout_seconds":1},"WORKERS_STOP","STOPPED"),
            ("/api/owner/runtime/operations/start",{},"OPERATIONS_START","RUNNING"),
            ("/api/owner/runtime/operations/stop",{"timeout_seconds":1},"OPERATIONS_STOP","STOPPED"),
            ("/api/owner/runtime/mailbox/start",{},"MAILBOX_PROCESSING_START","RUNNING"),
            ("/api/owner/runtime/mailbox/stop",{"timeout_seconds":1},"MAILBOX_PROCESSING_STOP","STOPPED"),
            ("/api/owner/runtime/stop",{"timeout_seconds":1},"STOP","STOPPED"),
        ]
        for path,payload,operation,state in requests:
            with self.request_json(path,payload,token=self.owner_session) as response:
                encoded=response.read().decode("utf-8")
            self.assertNotIn(secret,encoded,path)
            result=json.loads(encoded)
            self.assertEqual(operation,result["operation"])
            self.assertEqual(state,result["status"]["state"] if "state" in result["status"] else result["status"]["supervisor"])
            self.assertTrue(result["shutdown_complete"]) if operation.endswith("_STOP") or operation=="STOP" else None
        self.assertIn(self.server.runtime_host["operations"],lifecycle.managed_services)
        self.assertIn(self.server.runtime_host["mailbox_processing"],lifecycle.managed_services)


    def test_runtime_status_reports_prepared_host_as_not_executable(self):
        class Lifecycle:
            def status(self):
                return {"state":"PREPARED_NOT_STARTED","ready":False,"active_ticks":0}
        class WorkerPool:
            def status(self):
                return {"supervisor":"READY_NOT_STARTED","active_workers":0}
        self.server.runtime_host={"lifecycle":Lifecycle(),"supervisor":object(),
            "worker_supervisor":WorkerPool(),"model_adapters":[],"mailbox_workers":{}}
        with self.request("/api/runtime/status",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            status=json.loads(response.read())
        self.assertEqual(status["lifecycle"]["state"],"PREPARED_NOT_STARTED")
        self.assertFalse(status["can_accept_supervisor_ticks"])
        self.assertFalse(status["execution_enabled"])
        self.assertFalse(status["workers_started"])
        self.assertEqual(status["worker_pool"]["supervisor"],"READY_NOT_STARTED")
        self.assertEqual(status["supervisor_mode"],"BLOCKED_UNTIL_READY")

    def test_runtime_status_projects_component_telemetry_and_never_serializes_secrets(self):
        class Lifecycle:
            def status(self):
                return {"state":"PREPARED_NOT_STARTED","ready":False,"active_ticks":0,
                    "process_session_id":"must-not-leak","access_token":"must-not-leak",
                    "checks":{"database":"OK","ledger":"OK","environment":{"SECRET":"must-not-leak"}}}
        class WorkerPool:
            def status(self):
                return {"supervisor":"READY_NOT_STARTED","active_workers":0,
                    "access_token":"must-not-leak","workers":[
                        {"agent_id":"test-agent","status":"IDLE","completed_runs":1,
                         "access_token":"must-not-leak"}]}
        class Operations:
            def status(self):
                return {"state":"PREPARED","started":False,"last_error_code":None,
                    "environment":{"SECRET":"must-not-leak"},
                    "schedule_poller":{"access_token":"must-not-leak"},
                    "retention":{"status":"NEVER_RUN","artifacts_expired":0,
                                 "credential":"must-not-leak"}}
        class MailboxProcessing:
            def status(self):
                return {"state":"PREPARED_NOT_STARTED","worker_count":1,
                    "external_actions_enabled":False,"session_token":"must-not-leak"}

        self.server.runtime_host={"lifecycle":Lifecycle(),"supervisor":object(),
            "worker_supervisor":WorkerPool(),"operations":Operations(),
            "mailbox_processing":MailboxProcessing(),"model_adapters":[],
            "mailbox_workers":{}}
        with self.request("/api/runtime/status",
                headers={"Authorization":"Bearer "+self.owner_session}) as response:
            payload=response.read().decode("utf-8")
            status=json.loads(payload)
        self.assertNotIn("must-not-leak",payload)
        self.assertEqual(status["lifecycle"]["state"],"PREPARED_NOT_STARTED")
        self.assertEqual(status["lifecycle"]["checks"],{"database":"OK","ledger":"OK"})
        self.assertEqual(status["worker_pool"]["supervisor"],"READY_NOT_STARTED")
        self.assertEqual(status["worker_pool"]["workers"][0]["agent_id"],"test-agent")
        self.assertEqual(status["operations"]["state"],"PREPARED")
        self.assertEqual(status["operations"]["retention"]["status"],"NEVER_RUN")
        self.assertEqual(status["mailbox_processing"]["state"],"PREPARED_NOT_STARTED")
        self.assertFalse(status["execution_enabled"])


    def test_knowledge_observatory_endpoints_are_owner_authenticated_read_only_and_empty_by_default(self) -> None:
        with self.request("/api/knowledge/summary", headers={"Authorization":"Bearer "+self.owner_session}) as response:
            summary = json.loads(response.read())
        self.assertEqual(summary["sources"], 0)
        self.assertEqual(summary["enabled_sources"], 0)
        self.assertEqual(summary["quarantined_documents"], 0)
        for endpoint in ("/api/knowledge/sources", "/api/knowledge/documents", "/api/knowledge/claims"):
            with self.request(endpoint, headers={"Authorization":"Bearer "+self.owner_session}) as response:
                self.assertEqual(json.loads(response.read()), [])
        with self.assertRaises(HTTPError) as raised:
            self.request("/api/knowledge/summary", headers={})
        self.assertEqual(raised.exception.code, 401)

    def test_knowledge_http_boundary_rejects_posts_and_raw_byte_routes(self) -> None:
        payload = {
            "recipient_id": "test-agent",
            "subject": "must not fall through to generic message dispatch",
            "body": "knowledge write attempt",
        }
        with sqlite3.connect(self.database) as db:
            before = {
                "events": db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0],
                "messages": db.execute("SELECT COUNT(*) FROM coordination_messages").fetchone()[0],
                "sources": db.execute("SELECT COUNT(*) FROM knowledge_sources").fetchone()[0],
                "documents": db.execute("SELECT COUNT(*) FROM knowledge_documents").fetchone()[0],
                "claims": db.execute("SELECT COUNT(*) FROM knowledge_claims").fetchone()[0],
            }

        for endpoint in (
            "/api/knowledge",
            "/api/knowledge/sources",
            "/api/knowledge/documents/bytes",
            "/api/knowledge/claims/review",
        ):
            with self.subTest(endpoint=endpoint):
                with self.assertRaises(HTTPError) as raised:
                    self.request_json(endpoint, payload, token=self.owner_session)
                self.assertEqual(raised.exception.code, 405)

        with self.assertRaises(HTTPError) as byte_route:
            self.request("/api/knowledge/documents/document-secret/bytes",
                headers={"Authorization": "Bearer " + self.owner_session})
        self.assertEqual(byte_route.exception.code, 404)

        with sqlite3.connect(self.database) as db:
            after = {
                "events": db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0],
                "messages": db.execute("SELECT COUNT(*) FROM coordination_messages").fetchone()[0],
                "sources": db.execute("SELECT COUNT(*) FROM knowledge_sources").fetchone()[0],
                "documents": db.execute("SELECT COUNT(*) FROM knowledge_documents").fetchone()[0],
                "claims": db.execute("SELECT COUNT(*) FROM knowledge_claims").fetchone()[0],
            }
        self.assertEqual(after, before)
    def test_revoked_owner_session_cannot_read_knowledge_projection(self) -> None:
        revoked = self.server.owner_sessions.issue()
        self.server.owner_sessions.revoke(revoked)
        with self.assertRaises(HTTPError) as raised:
            self.request("/api/knowledge/summary", headers={"Authorization":"Bearer "+revoked})
        self.assertEqual(raised.exception.code, 401)
        with self.assertRaises(PermissionError):
            self.server.knowledge.summary_authenticated(owner_token=revoked)

    def test_gdi_owner_read_facades_verify_inside_each_read_transaction(self) -> None:
        authority = self.server.owner_sessions
        original = authority.verify
        observed = []
        def verify_in_transaction(token, *, _connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(token, _connection=_connection)
        authority.verify = verify_in_transaction
        try:
            self.server.knowledge.summary_authenticated(owner_token=self.owner_session)
            self.server.knowledge.list_sources_authenticated(owner_token=self.owner_session)
            self.server.research_intelligence.summary_authenticated(owner_token=self.owner_session)
            self.server.public_web_research.list_authenticated(owner_token=self.owner_session)
        finally:
            authority.verify = original
        self.assertEqual(len(observed), 4)
        self.assertTrue(all(observed))

    def test_revoked_owner_session_cannot_read_research_projections(self) -> None:
        revoked = self.server.owner_sessions.issue()
        self.server.owner_sessions.revoke(revoked)
        for endpoint in ("/api/research/summary", "/api/owner/research/searches"):
            with self.assertRaises(HTTPError) as raised:
                self.request(endpoint, headers={"Authorization":"Bearer "+revoked})
            self.assertEqual(raised.exception.code, 401)

    def test_unknown_path_is_not_served(self) -> None:
        with self.assertRaises(HTTPError) as raised:
            self.request("/not-a-file")
        self.assertEqual(raised.exception.code, 404)

    def test_mutations_remain_disabled(self) -> None:
        with self.assertRaises(HTTPError) as raised:
            self.request("/api/missions", method="POST")
        self.assertEqual(raised.exception.code, 405)

    def test_non_loopback_host_header_is_rejected(self) -> None:
        with self.assertRaises(HTTPError) as raised:
            self.request("/api/health", headers={"Host": "untrusted.example"})
        self.assertEqual(raised.exception.code, 403)


    def test_whetzy_integration_status_http_endpoint_is_read_only_and_truthful(self) -> None:
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/whetzy/integration-status")
        self.assertEqual(unauthenticated.exception.code, 401)
        with self.request("/api/whetzy/integration-status",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            status = json.loads(response.read())
        self.assertEqual(status["business_unit_id"], "whetzy")
        self.assertEqual(status["status"], "not_connected")
        self.assertTrue(status["runtime_host_attached"])
        self.assertFalse(status["authorization_gateway_available"])
        self.assertFalse(status["github_reader_injected"])
        self.assertFalse(status["current_connectivity_verified"])
        self.assertEqual(status["effective_autonomy_level"], 1)
        self.assertFalse(status["write_access_enabled"])
        self.assertFalse(status["production_access_enabled"])
        self.assertFalse(status["financial_access_enabled"])
        self.assertFalse(status["model_ingestion_enabled"])

    def test_whetzy_integration_status_http_route_does_not_require_stewardship_store(self) -> None:
        del self.server.whetzy_stewardship
        with self.request("/api/whetzy/integration-status",headers={"Authorization":"Bearer "+self.owner_session}) as response:
            status = json.loads(response.read())
        self.assertEqual(status["status"], "not_connected")
        self.assertIsNone(status["business_metrics"])
        self.assertIsNone(status["active_whetzy_agents"])

    def test_model_policy_evidence_inventory_is_owner_only_and_read_only(self) -> None:
        with self.assertRaises(HTTPError) as raised:
            self.request("/api/owner/models/policy-evidence")
        self.assertEqual(raised.exception.code,401)
        with self.request("/api/owner/models/policy-evidence?type=terms&limit=10",
            headers={"Authorization":"Bearer "+self.owner_session}) as response:
            inventory=json.loads(response.read())
        self.assertEqual(inventory,[])
        with self.assertRaises(HTTPError) as invalid:
            self.request("/api/owner/models/policy-evidence?type=unknown",
                headers={"Authorization":"Bearer "+self.owner_session})
        self.assertEqual(invalid.exception.code,400)


    def test_model_evidence_http_detail_is_owner_only_and_maps_invalid_records(self) -> None:
        import base64, hashlib
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/models/evidence")
        self.assertEqual(unauthenticated.exception.code, 401)
        fgt_headers = {"Authorization": "Bearer " + self.memory_owner_token}
        with self.assertRaises(HTTPError) as noncanonical_owner:
            self.request("/api/owner/models/evidence", headers=fgt_headers)
        self.assertEqual(noncanonical_owner.exception.code, 403)
        with self.assertRaises(HTTPError) as noncanonical_probe:
            self.request_json("/api/owner/models/probe",
                {"probe": "openrouter_public_catalog"}, token=self.memory_owner_token)
        self.assertEqual(noncanonical_probe.exception.code, 403)
        with self.assertRaises(HTTPError) as noncanonical_policy:
            self.request_json("/api/owner/models/policy-evidence",
                {"evidence_type": "terms", "source_ref": "https://provider.example/terms",
                 "observed_at": "2026-11-25T00:00:00+00:00",
                 "snapshot_content_b64": "dGVybXM="}, token=self.memory_owner_token)
        self.assertEqual(noncanonical_policy.exception.code, 403)
        headers = {"Authorization": "Bearer " + self.owner_session}
        raw = b'{"data":[]}'
        digest = hashlib.sha256(raw).hexdigest()
        recorded = self.model_evidence_archive.record_probe(owner_id="owner",
            probe_name="openrouter_public_catalog", result={
                "source": "https://openrouter.ai/api/v1/models",
                "observed_at": "2026-11-25T00:00:00+00:00",
                "snapshot_sha256": digest,
                "snapshot_content_b64": base64.b64encode(raw).decode("ascii"),
                "provider": "OpenRouter",
                "access_token": "must-not-leak",
            })
        with self.request("/api/owner/models/evidence", headers=headers) as response:
            inventory = json.loads(response.read())
        self.assertEqual(len(inventory), 1)
        self.assertNotIn("metadata_json", inventory[0])
        self.assertNotIn("access_token", inventory[0]["metadata"])
        with self.request("/api/owner/models/evidence/" + recorded["evidence_id"],
                          headers=headers) as response:
            detail = json.loads(response.read())
        self.assertEqual(base64.b64decode(detail["snapshot_content_b64"]), raw)
        self.assertNotIn("access_token", detail["metadata"])
        with self.assertRaises(HTTPError) as missing:
            self.request("/api/owner/models/evidence/not-a-real-record", headers=headers)
        self.assertEqual(missing.exception.code, 404)
        with self.assertRaises(HTTPError) as missing_policy:
            self.request("/api/owner/models/policy-evidence/not-a-real-record", headers=headers)
        self.assertEqual(missing_policy.exception.code, 404)

        archive = self.server.runtime_host["model_evidence_archive"]
        def invalid_inventory(**kwargs):
            raise RuntimeError("corrupt evidence metadata")
        archive.list_evidence = invalid_inventory
        with self.assertRaises(HTTPError) as unavailable:
            self.request("/api/owner/models/evidence", headers=headers)
        self.assertEqual(unavailable.exception.code, 503)

    def test_model_evidence_post_contract_rejects_unknown_fields(self) -> None:
        with self.assertRaises(HTTPError) as probe:
            self.request_json("/api/owner/models/probe",
                {"probe": "openrouter_public_catalog", "api_key": "must-not-be-accepted"},
                token=self.owner_session)
        self.assertEqual(probe.exception.code, 400)
        with self.assertRaises(HTTPError) as policy:
            self.request_json("/api/owner/models/policy-evidence",
                {"evidence_type": "terms", "source_ref": "https://provider.example/terms",
                 "observed_at": "2026-11-25T00:00:00+00:00",
                 "snapshot_content_b64": "dGVybXM=", "unexpected": "must-not-be-accepted"},
                token=self.owner_session)
        self.assertEqual(policy.exception.code, 400)

    def test_read_only_pilot_inventory_and_detail_are_owner_only(self):
        pilot=self.server.runtime_host["read_only_pilot"]
        pilot.prepare(owner_token=self.owner_session,pilot_id="pilot-http",
            principal_ids=["mail-sender","mail-recipient"],approval_ref="approval:http",
            scope={"capabilities":["runtime.status.read"],"external_effects":False,"financial_actions":False})
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/pilots")
        self.assertEqual(unauthenticated.exception.code,401)
        headers={"Authorization":"Bearer "+self.owner_session}
        with self.request("/api/owner/pilots?limit=10",headers=headers) as response:
            rows=json.loads(response.read())
        self.assertEqual([row["pilot_id"] for row in rows],["pilot-http"])
        with self.request("/api/owner/pilots/pilot-http",headers=headers) as response:
            detail=json.loads(response.read())
        self.assertEqual(detail["status"],"PREPARED")
        self.assertEqual(detail["principal_ids"],["mail-recipient","mail-sender"])
        with self.request_json("/api/agent/pilot/review",{
            "pilot_id":"pilot-http","evidence_refs":["pilot-review:evidence"]
        },token=self.agent_tokens["pilot-reviewer"]) as response:
            review=json.loads(response.read())
        self.assertEqual(review["status"],"INDEPENDENT_PASS")
        with self.request_json("/api/owner/pilot/accept",{
            "pilot_id":"pilot-http","acceptance_ref":"owner:pilot-acceptance"
        },token=self.owner_session) as response:
            accepted=json.loads(response.read())
        self.assertEqual(accepted["status"],"OWNER_ACCEPTED")
        with self.assertRaises(HTTPError) as missing:
            self.request("/api/owner/pilots/not-found",headers=headers)
        self.assertEqual(missing.exception.code,404)

    def test_commercial_workspace_endpoint_is_owner_only_and_read_only(self):
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/commercial/workspace")
        self.assertEqual(unauthenticated.exception.code,401)
        headers={"Authorization":"Bearer "+self.memory_owner_token}
        with self.request("/api/owner/commercial/workspace",headers=headers) as response:
            result=json.loads(response.read())
        self.assertTrue(result["read_only"])
        self.assertFalse(result["controls"]["external_effects_enabled"])
        self.assertFalse(result["controls"]["financial_actions_enabled"])
        self.assertFalse(result["controls"]["bank_verified"])
        self.assertEqual(result["counts"]["orders"],0)

    def test_business_studio_workspace_endpoint_is_owner_only_and_read_only(self):
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/business-studio/workspace")
        self.assertEqual(unauthenticated.exception.code,401)
        headers={"Authorization":"Bearer "+self.memory_owner_token}
        with self.request("/api/owner/business-studio/workspace?limit=10",headers=headers) as response:
            result=json.loads(response.read())
        self.assertTrue(result["read_only"])
        self.assertEqual(result["marketplace"]["status"],"FOUNDATIONS_IMPLEMENTED_NOT_OPERATIONAL")
        self.assertFalse(result["controls"]["external_provider_onboarding_enabled"])
        self.assertFalse(result["controls"]["public_listing_enabled"])
        self.assertFalse(result["controls"]["financial_actions_enabled"])

    def test_external_provider_dossier_and_capability_are_separately_gated(self):
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request_json("/api/owner/business-studio/providers",{
                "display_label":"Candidate","legal_entity_ref":"legal:1","accountable_person_ref":"person:1",
                "jurisdiction_code":"GR","legal_status_ref":"legal:2","tax_status_ref":"tax:1",
                "terms_acceptance_ref":"terms:1","privacy_review_ref":"privacy:1","data_processing_role":"NONE"
            },token="")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.request_json("/api/owner/business-studio/providers",{
            "display_label":"Candidate","legal_entity_ref":"legal:1","accountable_person_ref":"person:1",
            "jurisdiction_code":"GR","legal_status_ref":"legal:2","tax_status_ref":"tax:1",
            "terms_acceptance_ref":"terms:1","privacy_review_ref":"privacy:1","data_processing_role":"NONE"
        },token=self.memory_owner_token) as response:
            provider=json.loads(response.read())
        self.assertEqual("DENIED",provider["runtime_access"])
        with self.request("/api/owner/business-studio/providers",headers={
            "Authorization":"Bearer "+self.memory_owner_token
        }) as response:
            inventory=json.loads(response.read())["records"]
        self.assertEqual(provider["provider_id"],inventory[0]["provider_id"])
        self.assertNotIn("legal_entity_ref",inventory[0])
        with self.request_json("/api/owner/business-studio/providers/capabilities",{
            "provider_id":provider["provider_id"],"capability_name":"public-document-review","version":1,
            "scope":{"allowed_tools":["read_document"],"allowed_data_classes":["PUBLIC"],"deliverable_types":["review_report"]},
            "evidence_refs":["capability:evidence:1"],"expires_at":"2027-01-01T00:00:00+00:00"
        },token=self.memory_owner_token) as response:
            capability=json.loads(response.read())
        with self.request_json("/api/agent/business-studio/providers/capabilities/review",{
            "capability_id":capability["capability_id"],"decision":"APPROVE_DOSSIER",
            "rationale":"Independent evidence review only","evidence_ref":"review:evidence:1",
            "conflict_of_interest":False,"conflict_declaration_ref":"conflict:none:1"
        },token=self.agent_tokens["pilot-reviewer"]) as response:
            reviewed=json.loads(response.read())
        self.assertEqual("REVIEWED_NOT_OWNER_APPROVED",reviewed["status"])
        with self.request_json("/api/owner/business-studio/providers/capabilities/approve",{
            "capability_id":capability["capability_id"],"approval_evidence_ref":"FGT:approval:1"
        },token=self.memory_owner_token) as response:
            approved=json.loads(response.read())
        self.assertEqual("OWNER_APPROVED_NOT_AUTHORIZED",approved["status"])
        self.assertEqual("DENIED",approved["job_authority"])

    def test_accounting_document_evidence_requires_agent_review_and_fgt_approval(self):
        with self.request_json("/api/owner/finance/documents",{
            "entity_key":"WI_OPERATING","document_type":"EXPENSE_RECEIPT",
            "counterparty_ref_hash":"a"*64,"document_reference":"receipt:001",
            "document_date":"2026-11-25","due_date":None,"currency":"EUR",
            "source_stated_gross_minor":10000,"source_stated_tax_minor":None,
            "expense_category":"SOFTWARE","source_evidence_ref":"document:evidence",
            "source_document_sha256":"b"*64
        },token=self.memory_owner_token) as response:
            document=json.loads(response.read())
        self.assertEqual("RECORDED_UNCLASSIFIED",document["status"])
        with self.request_json("/api/agent/finance/documents/review",{
            "document_id":document["document_id"],"decision":"REVIEW_SOURCE",
            "rationale":"Evidence reviewed","evidence_ref":"review:evidence",
            "conflict_of_interest":False,"conflict_declaration_ref":"conflict:none"
        },token=self.agent_tokens["pilot-reviewer"]) as response:
            json.loads(response.read())
        with self.request_json("/api/owner/finance/documents/approve",{
            "document_id":document["document_id"],"approval_evidence_ref":"FGT:document:approval"
        },token=self.memory_owner_token) as response:
            approved=json.loads(response.read())
        self.assertFalse(approved["journal_posted"])
        self.assertEqual("UNASSESSED",approved["tax_treatment"])
        with self.request_json("/api/owner/finance/documents/payment-evidence",{
            "document_id":document["document_id"],"payment_direction":"SUPPLIER_PAYMENT",
            "payment_date":"2026-11-25","currency":"EUR","amount_minor":2500,
            "source_evidence_ref":"bank:statement:line","source_document_sha256":"c"*64,
            "idempotency_key":"http:payment-evidence:001"
        },token=self.memory_owner_token) as response:
            payment=json.loads(response.read())
        self.assertEqual("RECORDED_NOT_BANK_VERIFIED",payment["status"])
        self.assertFalse(payment["bank_verified"])
        with self.request("/api/owner/finance/documents",headers={
            "Authorization":"Bearer "+self.memory_owner_token
        }) as response:
            rows=json.loads(response.read())["documents"]
        self.assertNotIn("counterparty_ref_hash",rows[0])

    def test_duplicate_accounting_document_source_hash_returns_409_without_partial_event(self):
        payload={
            "entity_key":"WI_OPERATING","document_type":"EXPENSE_RECEIPT",
            "counterparty_ref_hash":"d"*64,"document_reference":"receipt:duplicate-source",
            "document_date":"2026-12-01","due_date":None,"currency":"EUR",
            "source_stated_gross_minor":4200,"source_stated_tax_minor":None,
            "expense_category":"SOFTWARE","source_evidence_ref":"document:evidence:duplicate",
            "source_document_sha256":"e"*64,
        }
        with self.request_json("/api/owner/finance/documents",payload,
            token=self.memory_owner_token) as response:
            first=json.loads(response.read())
        self.assertEqual("RECORDED_UNCLASSIFIED",first["status"])

        with self.assertRaises(HTTPError) as duplicate:
            self.request_json("/api/owner/finance/documents",payload,
                token=self.memory_owner_token)
        self.assertEqual(409,duplicate.exception.code)

        with sqlite3.connect(self.database) as db:
            documents=db.execute(
                "SELECT COUNT(*) FROM accounting_documents WHERE source_document_sha256=?",
                ("e"*64,)).fetchone()[0]
            events=db.execute(
                "SELECT COUNT(*) FROM accounting_document_events WHERE document_id=?",
                (first["document_id"],)).fetchone()[0]
        self.assertEqual(1,documents)
        self.assertEqual(1,events)

    def test_accounting_document_event_failure_rolls_back_document_insert(self):
        with sqlite3.connect(self.database) as db:
            db.execute("""
                CREATE TRIGGER reject_accounting_document_event
                BEFORE INSERT ON accounting_document_events
                BEGIN SELECT RAISE(ABORT,'forced event persistence conflict'); END
            """)
        payload={
            "entity_key":"WI_OPERATING","document_type":"EXPENSE_RECEIPT",
            "counterparty_ref_hash":"f"*64,"document_reference":"receipt:atomicity-check",
            "document_date":"2026-12-02","due_date":None,"currency":"EUR",
            "source_stated_gross_minor":5100,"source_stated_tax_minor":None,
            "expense_category":"SOFTWARE","source_evidence_ref":"document:evidence:atomicity",
            "source_document_sha256":"a"*64,
        }
        with self.assertRaises(HTTPError) as failed:
            self.request_json("/api/owner/finance/documents",payload,
                token=self.memory_owner_token)
        self.assertEqual(409,failed.exception.code)

        with sqlite3.connect(self.database) as db:
            documents=db.execute(
                "SELECT COUNT(*) FROM accounting_documents WHERE source_document_sha256=?",
                ("a"*64,)).fetchone()[0]
            events=db.execute(
                "SELECT COUNT(*) FROM accounting_document_events WHERE evidence_ref=?",
                ("document:evidence:atomicity",)).fetchone()[0]
        self.assertEqual(0,documents)
        self.assertEqual(0,events)

    def test_financial_recovery_backup_receipts_and_events_are_immutable(self):
        with sqlite3.connect(self.database) as db:
            db.execute(
                "INSERT INTO financial_backup_records VALUES(?,?,?,?,?,?,'ENCRYPTED_BACKUP_RECORDED')",
                ("backup:immutability","sha256:"+"1"*64,"2"*64,"3"*64,128,"2026-12-13T00:00:00+00:00"))
            db.execute(
                "INSERT INTO financial_recovery_events VALUES(?,?,?,?,?,?,?)",
                ("event:immutability","FGT","BACKUP_CREATED","backup:immutability",
                 "evidence:immutability","{}","2026-12-13T00:00:00+00:00"))
            for statement in (
                "UPDATE financial_backup_records SET status='ENCRYPTED_BACKUP_RECORDED' WHERE backup_id='backup:immutability'",
                "DELETE FROM financial_backup_records WHERE backup_id='backup:immutability'",
                "UPDATE financial_recovery_events SET event_type='ALTERED' WHERE event_id='event:immutability'",
                "DELETE FROM financial_recovery_events WHERE event_id='event:immutability'",
            ):
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(statement)
            self.assertEqual(1,db.execute(
                "SELECT COUNT(*) FROM financial_backup_records WHERE backup_id='backup:immutability'").fetchone()[0])
            self.assertEqual(1,db.execute(
                "SELECT COUNT(*) FROM financial_recovery_events WHERE event_id='event:immutability'").fetchone()[0])

    def test_revenue_assurance_reuses_the_callers_read_transaction(self):
        order_id="order:revenue-snapshot"
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO commercial_orders VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (order_id,"offer:revenue",1,"asset:revenue","version:1","provider-test",
                 "provider-order:revenue","a"*64,"EUR",1000,"SETTLED",
                 "2026-12-01T00:00:00+00:00","2026-12-01T00:00:00+00:00",None))
            db.execute("INSERT INTO commercial_settlements VALUES(?,?,?,?,?,?,?,?,?,?)",
                ("settlement:revenue",order_id,"provider-test","payout:revenue","EUR",
                 1000,100,900,"settlement:evidence","2026-12-01T00:00:00+00:00"))
        with sqlite3.connect(self.database) as db:
            db.execute("BEGIN")
            with patch("wi.revenue_assurance.sqlite3.connect",
                       side_effect=AssertionError("caller-owned snapshot must not open another database connection")):
                summary=RevenueAssurance(self.database).order_summary(
                    order_id=order_id,_connection=db)
            self.assertTrue(summary["settlement_recorded"])
            self.assertFalse(summary["bank_verified"])

    def test_financial_workspace_rejects_noncanonical_projection_databases(self):
        other_database=self.root/"other-finance.sqlite3"
        other_orders=CommercialOrderService(other_database)
        with self.assertRaisesRegex(ValueError,"RevenueAssurance"):
            FinancialOperationsWorkspace(database=self.database,
                owner_sessions=self.memory_owner_sessions,accounting=self.accounting_book,
                revenue_assurance=RevenueAssurance(other_database),order_service=self.commercial_orders)
        with self.assertRaisesRegex(ValueError,"CommercialOrderService"):
            FinancialOperationsWorkspace(database=self.database,
                owner_sessions=self.memory_owner_sessions,accounting=self.accounting_book,
                revenue_assurance=RevenueAssurance(self.database),order_service=other_orders)

    def test_chart_template_requires_policy_and_review_and_does_not_seed_accounts(self):
        with self.request_json("/api/owner/finance/accounting-policies",{
            "entity_key":"WI_OPERATING","version":1,"legal_entity_evidence_ref":"entity:chart:legal",
            "jurisdiction_code":"GR","fiscal_year_start":"01-01","accounting_basis":"ACCRUAL",
            "functional_currency":"EUR","reporting_currency":"EUR",
            "accountant_review_ref":"accountant:chart:review","tax_adviser_review_ref":"tax:chart:review"
        },token=self.memory_owner_token) as response:
            policy=json.loads(response.read())
        with self.request_json("/api/agent/finance/accounting-policies/review",{
            "policy_id":policy["policy_id"],"decision":"APPROVE_POLICY_DRAFT","rationale":"Review",
            "evidence_ref":"accounting:policy:review","conflict_of_interest":False,
            "conflict_declaration_ref":"conflict:none"
        },token=self.agent_tokens["pilot-reviewer"]) as response:
            json.loads(response.read())
        with self.request_json("/api/owner/finance/accounting-policies/approve",{
            "policy_id":policy["policy_id"],"approval_evidence_ref":"FGT:policy:approval"
        },token=self.memory_owner_token) as response:
            json.loads(response.read())
        accounts=[
            {"account_code":"1000","name":"Cash","account_type":"ASSET","normal_balance":"DEBIT"},
            {"account_code":"3000","name":"Owner equity","account_type":"EQUITY","normal_balance":"CREDIT"}
        ]
        with self.request_json("/api/owner/finance/chart-templates",{
            "policy_id":policy["policy_id"],"template_name":"WI base","version":1,
            "accounts":accounts,"source_evidence_ref":"coa:source"
        },token=self.memory_owner_token) as response:
            template=json.loads(response.read())
        with self.request_json("/api/agent/finance/chart-templates/review",{
            "template_id":template["template_id"],"decision":"APPROVE_TEMPLATE",
            "rationale":"Independent chart review","evidence_ref":"coa:review",
            "conflict_of_interest":False,"conflict_declaration_ref":"conflict:none"
        },token=self.agent_tokens["pilot-reviewer"]) as response:
            json.loads(response.read())
        with self.request_json("/api/owner/finance/chart-templates/approve",{
            "template_id":template["template_id"],"approval_evidence_ref":"FGT:coa:approval"
        },token=self.memory_owner_token) as response:
            approved=json.loads(response.read())
        self.assertEqual("APPROVED_TEMPLATE_NOT_APPLIED",approved["status"])
        self.assertFalse(approved["accounts_seeded"])
        with sqlite3.connect(self.database) as db:
            self.assertEqual(0,db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0])

    def test_opening_balance_lifecycle_is_reviewed_idempotent_and_fgt_posted(self):
        with self.request_json("/api/owner/finance/accounting-policies",{
            "entity_key":"WI_OPERATING","version":1,"legal_entity_evidence_ref":"entity:opening:legal",
            "jurisdiction_code":"GR","fiscal_year_start":"01-01","accounting_basis":"ACCRUAL",
            "functional_currency":"EUR","reporting_currency":"EUR",
            "accountant_review_ref":"accountant:opening:review","tax_adviser_review_ref":"tax:opening:review"
        },token=self.memory_owner_token) as response: policy=json.loads(response.read())
        with self.request_json("/api/agent/finance/accounting-policies/review",{
            "policy_id":policy["policy_id"],"decision":"APPROVE_POLICY_DRAFT","rationale":"Policy reviewed",
            "evidence_ref":"policy:opening:review","conflict_of_interest":False,
            "conflict_declaration_ref":"conflict:none"
        },token=self.agent_tokens["pilot-reviewer"]) as response: json.loads(response.read())
        with self.request_json("/api/owner/finance/accounting-policies/approve",{
            "policy_id":policy["policy_id"],"approval_evidence_ref":"FGT:policy:opening"
        },token=self.memory_owner_token) as response: json.loads(response.read())
        accounts=[
            {"account_code":"1000","name":"Cash","account_type":"ASSET","normal_balance":"DEBIT"},
            {"account_code":"3000","name":"Opening equity","account_type":"EQUITY","normal_balance":"CREDIT"}]
        with self.request_json("/api/owner/finance/chart-templates",{
            "policy_id":policy["policy_id"],"template_name":"Opening chart","version":1,
            "accounts":accounts,"source_evidence_ref":"chart:opening:source"
        },token=self.memory_owner_token) as response: chart=json.loads(response.read())
        with self.request_json("/api/agent/finance/chart-templates/review",{
            "template_id":chart["template_id"],"decision":"APPROVE_TEMPLATE","rationale":"Chart reviewed",
            "evidence_ref":"chart:opening:review","conflict_of_interest":False,
            "conflict_declaration_ref":"conflict:none"
        },token=self.agent_tokens["pilot-reviewer"]) as response: json.loads(response.read())
        with self.request_json("/api/owner/finance/chart-templates/approve",{
            "template_id":chart["template_id"],"approval_evidence_ref":"FGT:chart:opening"
        },token=self.memory_owner_token) as response: json.loads(response.read())
        with self.request_json("/api/owner/finance/accounting-controls/chart-apply",{
            "template_id":chart["template_id"],"evidence_ref":"FGT:chart:apply"
        },token=self.memory_owner_token) as response: applied=json.loads(response.read())
        self.assertEqual("APPLIED_NO_OPENING_BALANCES",applied["status"])
        import hashlib
        lines=[
            {"account_code":"1000","side":"DEBIT","amount_minor":5000,"memo":"Cash at opening"},
            {"account_code":"3000","side":"CREDIT","amount_minor":5000,"memo":"Opening equity"}]
        with self.request_json("/api/owner/finance/accounting-controls/opening-balances",{
            "policy_id":policy["policy_id"],"template_id":chart["template_id"],
            "effective_date":"2026-01-01","currency":"EUR","lines":lines,
            "source_evidence_ref":"opening:statement:ref",
            "source_sha256":hashlib.sha256(b"statement evidence").hexdigest(),
            "idempotency_key":"opening:http:2026-01:EUR"
        },token=self.memory_owner_token) as response: opening=json.loads(response.read())
        self.assertEqual("DRAFT",opening["status"])
        with self.request_json("/api/agent/finance/opening-balances/review",{
            "opening_id":opening["opening_id"],"decision":"APPROVE_OPENING_BALANCE",
            "rationale":"Source evidence and mapping reviewed","evidence_ref":"opening:review",
            "conflict_of_interest":False,"conflict_declaration_ref":"conflict:none"
        },token=self.agent_tokens["pilot-reviewer"]) as response: review=json.loads(response.read())
        self.assertEqual("REVIEWED_NOT_FGT_APPROVED",review["status"])
        with self.request_json("/api/owner/finance/accounting-controls/opening-balances/approve",{
            "opening_id":opening["opening_id"],"approval_evidence_ref":"FGT:opening:approve"
        },token=self.memory_owner_token) as response: posted=json.loads(response.read())
        self.assertEqual("POSTED",posted["status"])
        with self.request("/api/owner/finance/accounting-controls",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response: snapshot=json.loads(response.read())
        self.assertEqual(opening["opening_id"],snapshot["opening_balances"][0]["opening_id"])
        self.assertEqual("POSTED",snapshot["opening_balances"][0]["status"])
        with self.assertRaises(HTTPError) as denied:
            self.request("/api/owner/finance/accounting-controls")
        self.assertEqual(denied.exception.code,401)

    def test_period_close_requires_agent_review_and_fgt_final_lock(self):
        with self.request_json("/api/owner/finance/period-close",{
            "period":"2026-02","source_evidence_ref":"close:http:source"
        },token=self.memory_owner_token) as response:
            package=json.loads(response.read())
        self.assertEqual("DRAFT",package["status"])
        with self.request_json("/api/agent/finance/period-close/review",{
            "package_id":package["package_id"],"decision":"APPROVE_CLOSE_PACKAGE",
            "rationale":"Ledger snapshot reviewed","evidence_ref":"audit:http:review",
            "conflict_of_interest":False,"conflict_declaration_ref":"conflict:none"
        },token=self.agent_tokens["pilot-reviewer"]) as response:
            reviewed=json.loads(response.read())
        self.assertEqual("REVIEWED_NOT_FGT_APPROVED",reviewed["status"])
        with self.request_json("/api/owner/finance/period-close/approve",{
            "package_id":package["package_id"],"approval_evidence_ref":"FGT:http:close"
        },token=self.memory_owner_token) as response:
            closed=json.loads(response.read())
        self.assertEqual("CLOSED",closed["status"])
        with self.request("/api/owner/finance/period-close/"+package["package_id"],headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            detail=json.loads(response.read())
        self.assertEqual("CLOSED",detail["status"])
        self.assertEqual("NOT_VERIFIED",detail["snapshot"]["bank_authenticity"])

    def test_financial_recovery_status_exposes_encryption_and_restore_boundaries(self):
        with self.request("/api/owner/finance/recovery",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            result=json.loads(response.read())
        self.assertTrue(result["encrypted_backup"]["provider_ready"])
        self.assertEqual("DISABLED",result["restore"]["live_restore"])
        self.assertEqual("NOT_REHEARSED",result["restore"]["rollback_rehearsal"])
        self.assertEqual("NOT_CONFIGURED",result["external_backup_destination"])
        with self.assertRaises(HTTPError) as denied:
            self.request("/api/owner/finance/recovery")
        self.assertEqual(401,denied.exception.code)

    def test_period_close_packages_are_fgt_only_and_not_auto_approved(self):
        with self.request("/api/owner/finance/period-close",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            result=json.loads(response.read())
        self.assertEqual([],result["packages"])
        self.assertEqual("FGT_APPROVAL_REQUIRED",result["period_close"])
        with self.assertRaises(HTTPError) as denied:
            self.request("/api/owner/finance/period-close")
        self.assertEqual(401,denied.exception.code)

    def test_tax_obligation_create_review_and_tracking_approval_http_lifecycle(self):
        policy = self.accounting_policy_registry.create_policy(
            owner_session=self.memory_owner_token,
            entity_key="WI_OPERATING",
            version=1,
            legal_entity_evidence_ref="entity:http-tax-obligations",
            jurisdiction_code="GR",
            fiscal_year_start="01-01",
            accounting_basis="ACCRUAL",
            functional_currency="EUR",
            reporting_currency="EUR",
            accountant_review_ref="accountant:http-tax-review",
            tax_adviser_review_ref="tax-adviser:http-tax-review",
        )
        policy_review = self.accounting_policy_registry.review_policy(
            agent_token=self.agent_tokens["pilot-reviewer"],
            policy_id=policy["policy_id"],
            decision="APPROVE_POLICY_DRAFT",
            rationale="HTTP fixture policy review",
            evidence_ref="policy:http-tax-review",
            conflict_of_interest=False,
            conflict_declaration_ref="conflict:none",
        )
        self.assertEqual("REVIEWED_NOT_FGT_APPROVED", policy_review["status"])
        self.accounting_policy_registry.approve_internal_bookkeeping(
            owner_session=self.memory_owner_token,
            policy_id=policy["policy_id"],
            approval_evidence_ref="FGT:http-tax-policy",
        )

        source_digest = hashlib.sha256(b"http tax obligation source").hexdigest()
        create_payload = {
            "policy_id": policy["policy_id"],
            "obligation_type": "VAT_RETURN",
            "jurisdiction_code": "GR",
            "period_ref": "2026-Q4",
            "due_date": "2026-12-31",
            "currency": "EUR",
            "source_stated_amount_minor": 25000,
            "counterparty_ref_hash": None,
            "source_evidence_ref": "tax:http-source",
            "source_document_sha256": source_digest,
            "adviser_review_ref": "tax-adviser:http-reference",
            "idempotency_key": "tax:http:2026-Q4:VAT",
        }
        with self.request_json(
            "/api/owner/finance/tax-obligations",
            create_payload,
            token=self.memory_owner_token,
        ) as response:
            created = json.loads(response.read())
        self.assertEqual("DRAFT_UNASSESSED", created["status"])
        self.assertEqual("UNASSESSED", created["tax_treatment"])
        self.assertEqual("DISABLED", created["filing"])
        self.assertEqual("DISABLED", created["payment"])

        review_payload = {
            "obligation_id": created["obligation_id"],
            "decision": "ACKNOWLEDGE_SOURCE",
            "rationale": "HTTP reviewer acknowledged the source reference only",
            "evidence_ref": "tax-review:http-source",
            "conflict_of_interest": False,
            "conflict_declaration_ref": "conflict:none",
        }
        with self.request_json(
            "/api/agent/finance/tax-obligations/review",
            review_payload,
            token=self.agent_tokens["pilot-reviewer"],
        ) as response:
            reviewed = json.loads(response.read())
        self.assertEqual("REVIEWED_NOT_FGT_APPROVED", reviewed["status"])
        self.assertEqual("UNASSESSED", reviewed["tax_treatment"])

        with self.request_json(
            "/api/owner/finance/tax-obligations/approve",
            {
                "obligation_id": created["obligation_id"],
                "approval_evidence_ref": "FGT:http-tax-tracking-approval",
            },
            token=self.memory_owner_token,
        ) as response:
            approved = json.loads(response.read())
        self.assertEqual("APPROVED_FOR_TRACKING_ONLY", approved["status"])
        self.assertEqual("UNASSESSED", approved["tax_treatment"])
        self.assertEqual("DISABLED", approved["filing"])
        self.assertEqual("DISABLED", approved["payment"])

        with self.request_json(
            "/api/owner/finance/tax-obligations",
            create_payload,
            token=self.memory_owner_token,
        ) as response:
            retried = json.loads(response.read())
        self.assertTrue(retried["idempotent"])
        self.assertEqual(created["obligation_id"], retried["obligation_id"])
        self.assertEqual("APPROVED_FOR_TRACKING_ONLY", retried["status"])
        self.assertEqual("UNASSESSED", retried["tax_treatment"])
        self.assertEqual("DISABLED", retried["filing"])
        self.assertEqual("DISABLED", retried["payment"])

        with self.assertRaises(HTTPError) as owner_route_denied:
            self.request_json(
                "/api/owner/finance/tax-obligations",
                create_payload,
                token=self.agent_tokens["pilot-reviewer"],
            )
        self.assertEqual(403, owner_route_denied.exception.code)

        with self.assertRaises(HTTPError) as reviewer_route_denied:
            self.request_json(
                "/api/agent/finance/tax-obligations/review",
                review_payload,
                token=self.agent_tokens["mail-recipient"],
            )
        self.assertEqual(403, reviewer_route_denied.exception.code)


    def test_tax_obligations_inventory_is_fgt_only_and_unassessed(self):
        with self.request("/api/owner/finance/tax-obligations",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            result=json.loads(response.read())
        self.assertEqual([],result["obligations"])
        self.assertEqual("UNASSESSED",result["tax_determination"])
        self.assertEqual("DISABLED",result["filing"])
        with self.assertRaises(HTTPError) as denied:
            self.request("/api/owner/finance/tax-obligations")
        self.assertEqual(401,denied.exception.code)

    def test_cash_flow_forecast_is_fgt_invoked_and_not_actual_cash(self):
        with self.request_json("/api/owner/finance/cash-flow/forecast",{
            "currency":"EUR","horizon_days":30,"baseline_evidence_ref":"FGT:forecast:assumptions",
            "inflow_best_bps":10000,"inflow_base_bps":8000,"inflow_worst_bps":5000,
            "outflow_best_bps":10000,"outflow_base_bps":10000,"outflow_worst_bps":12000
        },token=self.memory_owner_token) as response:
            result=json.loads(response.read())
        self.assertEqual("DETERMINISTIC_LEDGER_BASIS_SCENARIOS",result["forecast_type"])
        self.assertEqual("NOT_VERIFIED",result["actual_cash"])
        self.assertEqual("NOT_ASSESSED",result["revenue_recognition"])
        self.assertEqual("DISABLED",result["payments"])
        with self.assertRaises(HTTPError) as denied:
            self.request_json("/api/owner/finance/cash-flow/forecast",{
                "currency":"EUR","horizon_days":30,"baseline_evidence_ref":"x",
                "inflow_best_bps":10000,"inflow_base_bps":8000,"inflow_worst_bps":5000,
                "outflow_best_bps":10000,"outflow_base_bps":10000,"outflow_worst_bps":12000
            },token="invalid")
        self.assertEqual(401,denied.exception.code)

    def test_treasury_compartment_inventory_is_fgt_only_and_non_executable(self):
        with self.request("/api/owner/finance/treasury-compartments",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            result=json.loads(response.read())
        self.assertEqual([],result["compartments"])
        self.assertEqual("DISABLED",result["cash_movement"])
        self.assertEqual("DISABLED",result["custody"])
        with self.assertRaises(HTTPError) as denied:
            self.request("/api/owner/finance/treasury-compartments")
        self.assertEqual(denied.exception.code,401)

    def test_cash_flow_forecast_rejects_non_fgt_before_parsing_payload(self):
        raw=b'{"currency":'
        headers=lambda token: {
            "Authorization":"Bearer "+token,
            "Content-Type":"application/json",
            "Origin":self.base,
        }
        with patch.object(self.cash_flow_forecast,"forecast") as forecast:
            for token in (self.owner_session,self.agent_tokens["mission-orchestrator"]):
                request=Request(self.base+"/api/owner/finance/cash-flow/forecast",
                    data=raw,method="POST",headers=headers(token))
                with self.assertRaises(HTTPError) as denied:
                    urlopen(request,timeout=3)
                self.assertEqual(403,denied.exception.code)
            invalid=Request(self.base+"/api/owner/finance/cash-flow/forecast",
                data=raw,method="POST",headers=headers("invalid"))
            with self.assertRaises(HTTPError) as unauthenticated:
                urlopen(invalid,timeout=3)
            self.assertEqual(401,unauthenticated.exception.code)
            self.assertFalse(forecast.called)

        # The POST draft endpoint shares the FGT-only treasury authority boundary.
        with patch.object(self.treasury_compartments,"create_draft") as create_draft:
            request=Request(self.base+"/api/owner/finance/treasury-compartments",
                data=raw,method="POST",headers=headers(self.owner_session))
            with self.assertRaises(HTTPError) as denied:
                urlopen(request,timeout=3)
            self.assertEqual(403,denied.exception.code)
            self.assertFalse(create_draft.called)

    def test_cash_flow_forecast_http_rejects_contract_bounds_and_oversized_body(self):
        payload={
            "currency":"EUR","horizon_days":30,"baseline_evidence_ref":"FGT:forecast:assumptions",
            "inflow_best_bps":10000,"inflow_base_bps":8000,"inflow_worst_bps":5000,
            "outflow_best_bps":10000,"outflow_base_bps":10000,"outflow_worst_bps":12000,
        }
        invalid_payloads=[
            {key:value for key,value in payload.items() if key!="currency"},
            {**payload,"unexpected_owner_id":"owner"},
            {**payload,"horizon_days":0},
        ]
        for invalid_payload in invalid_payloads:
            with self.assertRaises(HTTPError) as invalid:
                self.request_json("/api/owner/finance/cash-flow/forecast",
                    invalid_payload,token=self.memory_owner_token)
            self.assertEqual(400,invalid.exception.code)
        oversized={**payload,"padding":"x"*16000}
        with self.assertRaises(HTTPError) as too_large:
            self.request_json("/api/owner/finance/cash-flow/forecast",
                oversized,token=self.memory_owner_token)
        self.assertEqual(400,too_large.exception.code)

    def test_cash_flow_forecast_http_returns_503_when_service_is_not_attached(self):
        payload={
            "currency":"EUR","horizon_days":30,"baseline_evidence_ref":"FGT:forecast:assumptions",
            "inflow_best_bps":10000,"inflow_base_bps":8000,"inflow_worst_bps":5000,
            "outflow_best_bps":10000,"outflow_base_bps":10000,"outflow_worst_bps":12000,
        }
        service=self.server.runtime_host.pop("cash_flow_forecast")
        try:
            with self.assertRaises(HTTPError) as unavailable:
                self.request_json("/api/owner/finance/cash-flow/forecast",
                    payload,token=self.memory_owner_token)
            self.assertEqual(503,unavailable.exception.code)
        finally:
            self.server.runtime_host["cash_flow_forecast"]=service

    def test_treasury_inventory_denials_are_fgt_only_and_do_not_call_registry(self):
        with patch.object(self.treasury_compartments,"list_compartments") as listing:
            for token in (self.owner_session,self.agent_tokens["mission-orchestrator"]):
                with self.assertRaises(HTTPError) as denied:
                    self.request("/api/owner/finance/treasury-compartments?limit=not-an-integer",
                        headers={"Authorization":"Bearer "+token})
                self.assertEqual(403,denied.exception.code)
            self.assertFalse(listing.called)

    def test_treasury_inventory_enforces_limit_and_missing_service_contract(self):
        for query in ("limit=not-an-integer","limit=0","limit=201"):
            with self.assertRaises(HTTPError) as invalid:
                self.request("/api/owner/finance/treasury-compartments?"+query,
                    headers={"Authorization":"Bearer "+self.memory_owner_token})
            self.assertEqual(400,invalid.exception.code)

        service=self.server.runtime_host.pop("treasury_compartments")
        try:
            with self.assertRaises(HTTPError) as unavailable:
                self.request("/api/owner/finance/treasury-compartments",
                    headers={"Authorization":"Bearer "+self.memory_owner_token})
            self.assertEqual(503,unavailable.exception.code)
        finally:
            self.server.runtime_host["treasury_compartments"]=service

    def test_fgt_finance_post_routes_authorize_before_reading_any_request_body(self):
        paths=[
            "/api/owner/finance/recovery/backups",
            "/api/owner/finance/recovery/restore-preview",
            "/api/owner/finance/period-close",
            "/api/owner/finance/period-close/approve",
            "/api/owner/finance/tax-obligations",
            "/api/owner/finance/tax-obligations/approve",
            "/api/owner/finance/accounting-controls/chart-apply",
            "/api/owner/finance/accounting-controls/opening-balances",
            "/api/owner/finance/accounting-controls/opening-balances/approve",
            "/api/owner/finance/accounting-controls/period-locks",
            "/api/owner/finance/documents",
            "/api/owner/finance/documents/approve",
            "/api/owner/finance/documents/payment-evidence",
            "/api/owner/finance/chart-templates",
            "/api/owner/finance/chart-templates/approve",
            "/api/owner/finance/accounting-policies",
            "/api/owner/finance/accounting-policies/approve",
            "/api/owner/finance/cash-flow/forecast",
            "/api/owner/finance/treasury-compartments",
            "/api/owner/finance/treasury-compartments/approve",
            "/api/owner/finance/treasury-compartments/suspend",
        ]
        for path in paths:
            for token in (self.owner_session,self.agent_tokens["mission-orchestrator"]):
                request=Request(self.base+path,data=b'{"malformed":',
                    method="POST",headers={"Authorization":"Bearer "+token,
                        "Content-Type":"application/json","Origin":self.base})
                with self.assertRaises(HTTPError) as denied:
                    urlopen(request,timeout=3)
                self.assertEqual(403,denied.exception.code,path)

        invalid=Request(self.base+"/api/owner/finance/recovery/backups",
            data=b'{"malformed":',method="POST",
            headers={"Authorization":"Bearer invalid","Content-Type":"application/json","Origin":self.base})
        with self.assertRaises(HTTPError) as unauthenticated:
            urlopen(invalid,timeout=3)
        self.assertEqual(401,unauthenticated.exception.code)

    def test_fgt_finance_get_routes_normalize_invalid_and_non_fgt_principals(self):
        paths=[
            "/api/owner/finance/recovery",
            "/api/owner/finance/recovery/retention-preview",
            "/api/owner/finance/period-close",
            "/api/owner/finance/period-close/example-package",
            "/api/owner/finance/tax-obligations?limit=not-an-integer",
            "/api/owner/finance/treasury-compartments?limit=not-an-integer",
            "/api/owner/finance/operations?limit=not-an-integer",
            "/api/owner/finance/documents",
            "/api/owner/finance/accounting-controls",
            "/api/owner/finance/chart-templates",
            "/api/owner/finance/accounting-policies",
        ]
        for path in paths:
            for token,expected in (("invalid",401),(self.owner_session,403),
                                   (self.agent_tokens["mission-orchestrator"],403)):
                with self.assertRaises(HTTPError) as denied:
                    self.request(path,headers={"Authorization":"Bearer "+token})
                self.assertEqual(expected,denied.exception.code,path)

        verifier=self.server.verify_principal
        with patch.object(self.server,"verify_principal",
            side_effect=[verifier(self.memory_owner_token),PermissionError("revoked between checks")]):
            with self.assertRaises(HTTPError) as revoked:
                self.request("/api/owner/finance/recovery",
                    headers={"Authorization":"Bearer "+self.memory_owner_token})
            self.assertEqual(401,revoked.exception.code)

    def test_finance_get_routes_map_transaction_bound_owner_revocation_to_401(self):
        cases=[
            ("/api/owner/finance/recovery",self.financial_recovery,"snapshot"),
            ("/api/owner/finance/recovery/retention-preview",self.financial_recovery,"retention_preview"),
            ("/api/owner/finance/period-close",self.accounting_period_close,"list_packages"),
            ("/api/owner/finance/tax-obligations",self.tax_obligations,"list_obligations"),
            ("/api/owner/finance/treasury-compartments",self.treasury_compartments,"list_compartments"),
            ("/api/owner/finance/operations",self.financial_operations_workspace,"snapshot"),
            ("/api/owner/finance/documents",self.accounting_documents,"list_documents"),
            ("/api/owner/finance/accounting-controls",self.accounting_controls,"list_openings"),
            ("/api/owner/finance/chart-templates",self.accounting_chart_templates,"list_templates"),
            ("/api/owner/finance/accounting-policies",self.accounting_policy_registry,"list_policies"),
        ]
        for path,service,method in cases:
            with patch.object(service,method,
                side_effect=OwnerAuthenticationError("Owner session revoked during transaction-bound read")):
                with self.assertRaises(HTTPError) as revoked:
                    self.request(path,headers={"Authorization":"Bearer "+self.memory_owner_token})
                self.assertEqual(401,revoked.exception.code,path)

    def test_finance_post_maps_owner_revocation_to_401_and_domain_denial_to_403(self):
        payload={"period":"2026-12","source_evidence_ref":"period-close:source"}
        with patch.object(self.accounting_period_close,"prepare_close",
            side_effect=OwnerAuthenticationError("Owner session revoked during transaction-bound write")):
            with self.assertRaises(HTTPError) as revoked:
                self.request_json("/api/owner/finance/period-close",payload,
                    token=self.memory_owner_token)
            self.assertEqual(401,revoked.exception.code)

        with patch.object(self.accounting_period_close,"prepare_close",
            side_effect=PermissionError("Domain-level period-close denial")):
            with self.assertRaises(HTTPError) as denied:
                self.request_json("/api/owner/finance/period-close",payload,
                    token=self.memory_owner_token)
            self.assertEqual(403,denied.exception.code)

    def test_commercial_order_owner_revocation_is_mapped_to_401(self):
        with patch.object(self.commercial_orders, "list_orders",
            side_effect=OrderAuthorizationDenied("Owner session revoked during order read")):
            with self.assertRaises(HTTPError) as revoked_get:
                self.request("/api/owner/business-studio/orders",
                    headers={"Authorization": "Bearer " + self.memory_owner_token})
            self.assertEqual(401, revoked_get.exception.code)

        quote_payload = {
            "offer_id": "offer-unused",
            "buyer_ref_hash": "a" * 64,
            "source_evidence_ref": "quote:unused",
            "source_sha256": "b" * 64,
            "expires_at": "2030-01-01T00:00:00+00:00",
        }
        with patch.object(self.commercial_orders, "create_quote",
            side_effect=OrderAuthorizationDenied("Owner session revoked during quote write")):
            with self.assertRaises(HTTPError) as revoked_post:
                self.request_json("/api/owner/business-studio/quotes", quote_payload,
                    token=self.memory_owner_token)
            self.assertEqual(401, revoked_post.exception.code)

    def test_agent_finance_review_routes_authenticate_before_service_lookup(self):
        routes=[
            ("/api/agent/finance/documents/review","accounting_documents"),
            ("/api/agent/finance/period-close/review","accounting_period_close"),
            ("/api/agent/finance/tax-obligations/review","tax_obligations"),
            ("/api/agent/finance/treasury-compartments/review","treasury_compartments"),
            ("/api/agent/finance/opening-balances/review","accounting_controls"),
            ("/api/agent/finance/chart-templates/review","accounting_chart_templates"),
            ("/api/agent/finance/accounting-policies/review","accounting_policy_registry"),
        ]
        for path,service_key in routes:
            with self.assertRaises(HTTPError) as invalid:
                self.request_json(path,{"ignored":"body"},token="invalid")
            self.assertEqual(401,invalid.exception.code,path)
            with self.assertRaises(HTTPError) as wrong_role:
                self.request_json(path,{"ignored":"body"},token=self.owner_session)
            self.assertEqual(403,wrong_role.exception.code,path)

            service=self.server.runtime_host.pop(service_key)
            try:
                with self.assertRaises(HTTPError) as unavailable:
                    self.request_json(path,{"ignored":"body"},
                        token=self.agent_tokens["mission-orchestrator"])
                self.assertEqual(503,unavailable.exception.code,path)
            finally:
                self.server.runtime_host[service_key]=service

    def test_period_close_package_detail_preserves_domain_permission_denial_as_403(self):
        with patch.object(self.accounting_period_close,"get_package",
            side_effect=PermissionError("Domain-level package access denied")):
            with self.assertRaises(HTTPError) as denied:
                self.request("/api/owner/finance/period-close/package-http-denial",
                    headers={"Authorization":"Bearer "+self.memory_owner_token})
            self.assertEqual(403,denied.exception.code)

    def test_period_close_package_detail_maps_owner_revocation_to_401(self):
        with patch.object(self.accounting_period_close,"get_package",
            side_effect=OwnerAuthenticationError("Owner session revoked during package read")):
            with self.assertRaises(HTTPError) as revoked:
                self.request("/api/owner/finance/period-close/package-owner-revoked",
                    headers={"Authorization":"Bearer "+self.memory_owner_token})
            self.assertEqual(401,revoked.exception.code)

    def test_agent_finance_review_preserves_revoked_session_401_at_domain_recheck(self):
        token=self.agent_tokens["pilot-reviewer"]
        cases=[
            ("/api/agent/finance/documents/review",{
                "document_id":"doc-auth-recheck","decision":"REVIEW_SOURCE","rationale":"review",
                "evidence_ref":"evidence:doc-auth-recheck","conflict_of_interest":False,
                "conflict_declaration_ref":"conflict:none"}),
            ("/api/agent/finance/period-close/review",{
                "package_id":"close-auth-recheck","decision":"APPROVE_CLOSE_PACKAGE","rationale":"review",
                "evidence_ref":"evidence:close-auth-recheck","conflict_of_interest":False,
                "conflict_declaration_ref":"conflict:none"}),
            ("/api/agent/finance/tax-obligations/review",{
                "obligation_id":"tax-auth-recheck","decision":"ACKNOWLEDGE_SOURCE","rationale":"review",
                "evidence_ref":"evidence:tax-auth-recheck","conflict_of_interest":False,
                "conflict_declaration_ref":"conflict:none"}),
            ("/api/agent/finance/treasury-compartments/review",{
                "compartment_id":"treasury-auth-recheck","decision":"APPROVE_CLASSIFICATION","rationale":"review",
                "evidence_ref":"evidence:treasury-auth-recheck","conflict_of_interest":False,
                "conflict_declaration_ref":"conflict:none"}),
            ("/api/agent/finance/opening-balances/review",{
                "opening_id":"opening-auth-recheck","decision":"APPROVE_OPENING_BALANCE","rationale":"review",
                "evidence_ref":"evidence:opening-auth-recheck","conflict_of_interest":False,
                "conflict_declaration_ref":"conflict:none"}),
            ("/api/agent/finance/chart-templates/review",{
                "template_id":"chart-auth-recheck","decision":"APPROVE_TEMPLATE","rationale":"review",
                "evidence_ref":"evidence:chart-auth-recheck","conflict_of_interest":False,
                "conflict_declaration_ref":"conflict:none"}),
            ("/api/agent/finance/accounting-policies/review",{
                "policy_id":"policy-auth-recheck","decision":"APPROVE_POLICY_DRAFT","rationale":"review",
                "evidence_ref":"evidence:policy-auth-recheck","conflict_of_interest":False,
                "conflict_declaration_ref":"conflict:none"}),
        ]
        original_verify=self.agent_sessions.verify
        for path,payload in cases:
            with patch.object(self.agent_sessions,"verify",
                side_effect=[original_verify(token),RuntimeDenied("session revoked before domain transaction")]):
                with self.assertRaises(HTTPError) as denied:
                    self.request_json(path,payload,token=token)
                self.assertEqual(401,denied.exception.code,path)

    def test_financial_operations_overview_is_fgt_only_read_only_and_truthful(self):
        with self.request("/api/owner/finance/operations",headers={
            "Authorization":"Bearer "+self.memory_owner_token}) as response:
            snapshot=json.loads(response.read())
        self.assertTrue(snapshot["read_only"])
        self.assertEqual("WI_OPERATING_ONLY",snapshot["entity_compartment"])
        self.assertEqual("NOT_VERIFIED",snapshot["actual_cash_position"])
        self.assertEqual("UNASSESSED",snapshot["tax_vat"])
        self.assertEqual("DISABLED",snapshot["cash_movement"])
        with self.assertRaises(HTTPError) as denied:
            self.request("/api/owner/finance/operations")
        self.assertEqual(denied.exception.code,401)

    def test_accounting_policy_requires_independent_review_and_fgt_approval(self):
        with self.request_json("/api/owner/finance/accounting-policies",{
            "entity_key":"WI_OPERATING","version":1,"legal_entity_evidence_ref":"entity:legal:evidence",
            "jurisdiction_code":"GR","fiscal_year_start":"01-01","accounting_basis":"ACCRUAL",
            "functional_currency":"EUR","reporting_currency":"EUR",
            "accountant_review_ref":"accountant:review:evidence","tax_adviser_review_ref":"tax:review:evidence"
        },token=self.memory_owner_token) as response:
            policy=json.loads(response.read())
        self.assertEqual("DRAFT_UNASSESSED",policy["status"])
        with self.request_json("/api/agent/finance/accounting-policies/review",{
            "policy_id":policy["policy_id"],"decision":"APPROVE_POLICY_DRAFT",
            "rationale":"Independent evidence review","evidence_ref":"accounting:review",
            "conflict_of_interest":False,"conflict_declaration_ref":"conflict:none"
        },token=self.agent_tokens["pilot-reviewer"]) as response:
            reviewed=json.loads(response.read())
        self.assertEqual("REVIEWED_NOT_FGT_APPROVED",reviewed["status"])
        with self.request_json("/api/owner/finance/accounting-policies/approve",{
            "policy_id":policy["policy_id"],"approval_evidence_ref":"FGT:accounting-policy:approval"
        },token=self.memory_owner_token) as response:
            approved=json.loads(response.read())
        self.assertEqual("APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY",approved["status"])
        self.assertFalse(approved["posting_enabled"])
        self.assertEqual("NOT_CERTIFIED",approved["statutory_accounting"])

    def test_economy_policy_requires_fgt_approval_and_simulates_without_award(self):
        with self.request_json("/api/owner/economy/policies",{
            "policy_name":"merit-recognition","version":1,"max_agent_share_percent":100,
            "min_assessments":1,"minimum_sample_size":1,"policy_evidence_ref":"policy:evidence",
            "supersedes_policy_id":None
        },token=self.memory_owner_token) as response:
            policy=json.loads(response.read())
        self.assertEqual("DRAFT",policy["status"])
        with self.request_json("/api/owner/economy/policies/approve",{
            "policy_id":policy["policy_id"],"approval_evidence_ref":"FGT:policy:approval"
        },token=self.memory_owner_token) as response:
            approved=json.loads(response.read())
        self.assertEqual("APPROVED_FOR_SIMULATION_ONLY",approved["status"])
        with self.request_json("/api/owner/economy/reward-simulation/policy",{
            "policy_id":policy["policy_id"],"recognition_slots":10
        },token=self.memory_owner_token) as response:
            simulation=json.loads(response.read())
        self.assertEqual("SIMULATION_ONLY_NOT_AWARD",simulation["status"])
        self.assertEqual(policy["policy_id"],simulation["policy_id"])
        self.assertIsNone(simulation["financial_value"])

    def test_agent_dao_governance_inventory_is_owner_only_and_preserves_fgt_authority(self):
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/economy/governance")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.request("/api/owner/economy/governance",headers={
            "Authorization":"Bearer "+self.memory_owner_token
        }) as response:
            result=json.loads(response.read())
        body_ids={x["body"]["body_id"] for x in result["bodies"]}
        self.assertIn("contribution-merit",body_ids)
        self.assertEqual("FGT_RESERVED",result["decision_authority"])
        self.assertFalse(result["merit_to_permission_grant"])
        self.assertFalse(result["votes_execute_actions"])

    def test_contribution_integrity_signals_are_owner_only_and_non_automatic(self):
        self.ledger.append(actor_id="pilot-reviewer",actor_version="reviewer:v1",domain="quality-assurance",
            event_type="merit.assessed",aggregate_id="mail-sender",correlation_id="mail-sender",
            payload={"tier":"GOLD","non_financial_points":80,"sample_size":5,
                "evidence_refs":["evidence:shared"],"integrity_flags":[]})
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/economy/integrity")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.request("/api/owner/economy/integrity?events_per_agent=100",
            headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            result=json.loads(response.read())
        self.assertEqual("CANONICAL_APPEND_ONLY_EVENT_LEDGER",result["source"])
        self.assertFalse(result["policy"]["automatic_sanctions"])
        self.assertFalse(result["policy"]["automatic_permission_changes"])

    def test_agent_contribution_projection_is_owner_only_and_non_financial(self):
        self.ledger.append(actor_id="pilot-reviewer",actor_version="reviewer:v1",domain="quality-assurance",
            event_type="merit.assessed",aggregate_id="mail-sender",correlation_id="mail-sender",
            payload={"score":0.9,"tier":"GOLD","non_financial_points":90,
                "dimensions":{"correctness":0.9},"weights":{"correctness":1.0},
                "sample_size":10,"evidence_refs":["evidence:merit:1"],"integrity_flags":[],
                "rubric_version":"1.0.0","permissions_changed":False})
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/economy/contributions")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.request("/api/owner/economy/contributions?limit_agents=10&events_per_agent=100",
            headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            result=json.loads(response.read())
        self.assertEqual("CANONICAL_APPEND_ONLY_EVENT_LEDGER",result["source"])
        row=next(x for x in result["agents"] if x["agent_id"]=="mail-sender")
        self.assertEqual(90,row["non_financial_points"])
        self.assertEqual("NOT_COMPUTED",row["reputation_scalar"])
        self.assertFalse(result["policy"]["transferable_points"])
        self.assertFalse(result["policy"]["permissions_from_merit"])

        with self.request_json("/api/owner/economy/reward-simulation",{
            "recognition_slots":10,"max_agent_share_percent":100
        },token=self.memory_owner_token) as response:
            simulation=json.loads(response.read())
        self.assertEqual("SIMULATION_ONLY_NOT_AWARD",simulation["status"])
        self.assertFalse(simulation["transferable"])
        self.assertIsNone(simulation["financial_value"])

    def test_agent_contribution_projection_rejects_agent_revoked_owner_and_invalid_limits(self):
        self.ledger.append(actor_id="pilot-reviewer",actor_version="reviewer:v1",
            domain="quality-assurance",event_type="merit.assessed",
            aggregate_id="mail-sender",correlation_id="merit-http-negative",
            payload={"score":0.9,"tier":"GOLD","non_financial_points":90,
                "dimensions":{"correctness":0.9},"weights":{"correctness":1.0},
                "sample_size":10,"evidence_refs":["evidence:merit:http-negative"],
                "integrity_flags":[],"rubric_version":"1.0.0","permissions_changed":False})
        with self.assertRaises(HTTPError) as agent_denied:
            self.request("/api/owner/economy/contributions",headers={
                "Authorization":"Bearer "+self.agent_tokens["mail-sender"]})
        self.assertEqual(403,agent_denied.exception.code)
        with self.assertRaises(HTTPError) as bad_limit:
            self.request("/api/owner/economy/contributions?limit_agents=0",
                headers={"Authorization":"Bearer "+self.memory_owner_token})
        self.assertEqual(400,bad_limit.exception.code)
        self.memory_owner_sessions.revoke(self.memory_owner_token)
        with self.assertRaises(HTTPError) as revoked_owner:
            self.request("/api/owner/economy/contributions",headers={
                "Authorization":"Bearer "+self.memory_owner_token})
        self.assertEqual(401,revoked_owner.exception.code)

    def test_contribution_integrity_route_rejects_agent_revoked_owner_and_invalid_limits(self):
        self.ledger.append(actor_id="pilot-reviewer",actor_version="reviewer:v1",
            domain="quality-assurance",event_type="merit.assessed",
            aggregate_id="mail-sender",correlation_id="integrity-http-negative",
            payload={"tier":"GOLD","non_financial_points":80,"sample_size":5,
                "evidence_refs":["evidence:integrity:http-negative"],"integrity_flags":[],
                "permissions_changed":False})
        with self.assertRaises(HTTPError) as agent_denied:
            self.request("/api/owner/economy/integrity",headers={
                "Authorization":"Bearer "+self.agent_tokens["mail-sender"]})
        self.assertEqual(403,agent_denied.exception.code)
        with self.assertRaises(HTTPError) as bad_limit:
            self.request("/api/owner/economy/integrity?events_per_agent=0",
                headers={"Authorization":"Bearer "+self.memory_owner_token})
        self.assertEqual(400,bad_limit.exception.code)
        self.memory_owner_sessions.revoke(self.memory_owner_token)
        with self.assertRaises(HTTPError) as revoked_owner:
            self.request("/api/owner/economy/integrity",headers={
                "Authorization":"Bearer "+self.memory_owner_token})
        self.assertEqual(401,revoked_owner.exception.code)

    def test_deliverable_assurance_inventory_is_owner_only_and_submission_fails_closed(self):
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/business-studio/assurance")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.assertRaises(HTTPError) as not_active:
            self.request_json("/api/owner/business-studio/assurance/submissions",{
                "job_id":"job-not-active","submission_ref":"submission:evidence",
                "artifact_sha256":"a"*64,"evidence_refs":["artifact:evidence"]
            },token=self.memory_owner_token)
        self.assertEqual(not_active.exception.code,400)

    def test_marketplace_job_contract_is_zero_budget_and_not_activated(self):
        with self.request_json("/api/owner/business-studio/providers",{
            "display_label":"Job candidate","legal_entity_ref":"legal:job:1","accountable_person_ref":"person:job:1",
            "jurisdiction_code":"GR","legal_status_ref":"legal:job:2","tax_status_ref":"tax:job:1",
            "terms_acceptance_ref":"terms:job:1","privacy_review_ref":"privacy:job:1","data_processing_role":"NONE"
        },token=self.memory_owner_token) as response:
            provider=json.loads(response.read())
        with self.request_json("/api/owner/business-studio/providers/capabilities",{
            "provider_id":provider["provider_id"],"capability_name":"public-review","version":1,
            "scope":{"allowed_tools":["read_document"],"allowed_data_classes":["PUBLIC"],"deliverable_types":["review_report"]},
            "evidence_refs":["capability:job:evidence"],"expires_at":"2027-01-01T00:00:00+00:00"
        },token=self.memory_owner_token) as response:
            cap=json.loads(response.read())
        with self.request_json("/api/agent/business-studio/providers/capabilities/review",{
            "capability_id":cap["capability_id"],"decision":"APPROVE_DOSSIER","rationale":"Independent review",
            "evidence_ref":"review:job:evidence","conflict_of_interest":False,
            "conflict_declaration_ref":"conflict:none:job"
        },token=self.agent_tokens["pilot-reviewer"]) as response:
            json.loads(response.read())
        with self.request_json("/api/owner/business-studio/providers/capabilities/approve",{
            "capability_id":cap["capability_id"],"approval_evidence_ref":"FGT:cap:approve"
        },token=self.memory_owner_token) as response:
            json.loads(response.read())
        with self.request_json("/api/owner/business-studio/jobs",{
            "provider_id":provider["provider_id"],"capability_id":cap["capability_id"],
            "title":"Review a public document","task_scope":"Return a factual, evidence-linked report.",
            "deliverable_types":["review_report"],"acceptance_criteria":["Cite evidence","No personal data"],
            "deadline":"2027-01-01T00:00:00+00:00","budget_minor":0,"currency":"EUR",
            "confidentiality_ref":"confidentiality:job","ip_license_ref":"ip:job","cancellation_ref":"stop:job"
        },token=self.memory_owner_token) as response:
            job=json.loads(response.read())
        self.assertEqual("DRAFT_NOT_AUTHORIZED",job["status"])
        with self.request_json("/api/owner/business-studio/jobs/approve",{
            "job_id":job["job_id"],"approval_evidence_ref":"FGT:job:approve"
        },token=self.memory_owner_token) as response:
            approved=json.loads(response.read())
        self.assertEqual("OWNER_APPROVED_NOT_ACTIVATED",approved["status"])
        self.assertEqual("DISABLED",approved["activation"])

    def test_support_case_intake_requires_agent_session_and_owner_review(self):
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request_json("/api/agent/business-studio/support/cases",{
                "customer_ref_hash":"a"*64,"category":"PRIVACY","severity":"NORMAL",
                "summary":"Data access request","purpose_ref":"purpose:request","order_id":None
            })
        self.assertEqual(unauthenticated.exception.code,401)
        with self.request_json("/api/agent/business-studio/support/cases",{
            "customer_ref_hash":"a"*64,"category":"PRIVACY","severity":"NORMAL",
            "summary":"Data access request","purpose_ref":"purpose:request","order_id":None
        },token=self.agent_tokens["mail-sender"]) as response:
            case=json.loads(response.read())
        self.assertTrue(case["escalation_required"])
        self.assertEqual("DISABLED",case["external_contact"])
        with self.assertRaises(HTTPError) as owner_unauthenticated:
            self.request("/api/owner/business-studio/support/cases")
        self.assertEqual(owner_unauthenticated.exception.code,401)
        with self.request("/api/owner/business-studio/support/cases",headers={
            "Authorization":"Bearer "+self.memory_owner_token
        }) as response:
            rows=json.loads(response.read())["cases"]
        self.assertEqual(case["case_id"],rows[0]["case_id"])
        self.assertNotIn("customer_ref_hash",rows[0])

    def test_support_intake_rejects_direct_contact_data_and_owner_controls_retention(self):
        with self.assertRaises(HTTPError) as pii:
            self.request_json("/api/agent/business-studio/support/cases",{
                "customer_ref_hash":"b"*64,"category":"OTHER","severity":"LOW",
                "summary":"Call me at user@example.com","purpose_ref":"purpose:request","order_id":None
            },token=self.agent_tokens["mail-sender"])
        self.assertEqual(pii.exception.code,400)
        with self.request("/api/owner/business-studio/support/retention",
            headers={"Authorization":"Bearer "+self.memory_owner_token}) as response:
            preview=json.loads(response.read())
        self.assertEqual("DISABLED",preview["automatic_deletion"])

    def test_venture_studio_endpoint_derives_fgt_identity_and_enforces_zero_budget(self):
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/business-studio/ventures",method="POST")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.request_json("/api/owner/business-studio/ventures",{
            "action":"PROPOSE","venture_id":"venture-http","title":"Local tool",
            "problem_statement":"A bounded problem","evidence_refs":["source:http"],
            "cost_ceiling_eur":0
        },token=self.memory_owner_token) as response:
            result=json.loads(response.read())
        self.assertEqual(result["created_by"],"FGT")
        self.assertEqual(result["stage"],"DISCOVERED")
        with self.assertRaises(HTTPError) as paid:
            self.request_json("/api/owner/business-studio/ventures",{
                "action":"PROPOSE","venture_id":"venture-paid","title":"Paid tool",
                "problem_statement":"A bounded problem","evidence_refs":["source:http"],
                "cost_ceiling_eur":1
            },token=self.memory_owner_token)
        self.assertEqual(paid.exception.code,403)

    def test_product_studio_endpoints_create_non_executing_plan_and_immutable_version(self):
        with self.request_json("/api/owner/business-studio/development-plans",{
            "asset_id":"asset-studio-test","objective":"Build isolated internal prototype",
            "scope":["local module"],"acceptance_criteria":["deterministic output"],
            "evidence_refs":["source:plan:1"]
        },token=self.memory_owner_token) as response:
            plan=json.loads(response.read())
        self.assertEqual(plan["budget_eur"],0)
        self.assertEqual(plan["execution"],"NOT_AUTHORIZED")
        self.assertFalse(plan["network"])
        with self.request_json("/api/owner/business-studio/product-versions",{
            "asset_id":"asset-studio-test","product_version":"1.0.0",
            "development_plan_id":plan["plan_id"],"artifact_ref":"artifact:sha256:abc",
            "artifact_sha256":"a"*64,"changelog":"Initial isolated prototype record",
            "dependency_refs":["stdlib"],"license_status":"UNVERIFIED",
            "license_evidence_refs":["license:review:pending"],
            "provenance_refs":["source:commit:abc"],"rollback_ref":"rollback:version:1"
        },token=self.memory_owner_token) as response:
            version=json.loads(response.read())
        self.assertEqual(version["metadata"]["release_status"],"RECORDED_NOT_RELEASE_APPROVED")
        self.assertFalse(version["metadata"]["publication"])
        self.assertFalse(version["metadata"]["deployment"])

    def test_business_studio_qa_and_release_routes_require_separate_owner_and_agent_sessions(self):
        with self.assertRaises(HTTPError) as owner_required:
            self.request("/api/owner/business-studio/reviews/open",method="POST")
        self.assertEqual(owner_required.exception.code,401)
        with self.assertRaises(HTTPError) as agent_required:
            self.request("/api/agent/business-studio/reviews/decision",method="POST")
        self.assertEqual(agent_required.exception.code,401)

    def test_sensitive_get_route_inventory_rejects_unauthenticated_callers(self):
        protected_paths = (
            "/api/knowledge/summary",
            "/api/whetzy/integration-status",
            "/api/whetzy/summary",
            "/api/whetzy/proposals",
            "/api/institution/roadmap",
            "/api/institution/departments",
            "/api/operations/plans",
            "/api/ventures",
            "/api/research/summary",
            "/api/research/providers/status",
            "/api/providers/status",
            "/api/academy/competency-audit",
            "/api/wallet/readiness",
            "/api/learning/summary",
            "/api/coordination/summary",
            "/api/runtime/resources",
            "/api/runtime/status",
            "/api/runtime/runs",
            "/api/office-layout",
            "/api/presence",
            "/api/events",
            "/api/agents",
            "/api/tasks",
            "/api/missions",
            "/api/owner/runtime/clearance",
            "/api/owner/runtime/supervisor/runs",
            "/api/owner/models/evidence",
            "/api/owner/models/policy-evidence",
            "/api/owner/executive/telemetry",
            "/api/owner/jarvis/authority",
        )
        for path in protected_paths:
            with self.subTest(path=path):
                with self.assertRaises(HTTPError) as raised:
                    self.request(path)
                self.assertEqual(raised.exception.code, 401)

    def test_owner_supervisor_run_history_filters_untrusted_persisted_fields(self):
        self.server.runtime_host["supervisor"] = SimpleNamespace(
            owner_id="owner",
            agent_ids=("test-agent",),
            recent_runs=lambda *, limit, **kwargs: [{
                "request_id": "tick-http-1",
                "status": "COMPLETED",
                "started_at": "2026-12-06T00:00:00Z",
                "result": {
                    "request_id": "tick-http-1",
                    "status": "COMPLETED",
                    "results": [{
                        "agent_id": "test-agent",
                        "status": "IDLE",
                        "task_id": None,
                        "run_id": "a" * 32,
                        "artifact_hash": "a" * 64,
                        "access_token": "must-not-leak",
                    }],
                    "access_token": "must-not-leak",
                    "environment": {"SECRET": "must-not-leak"},
                },
                "access_token": "must-not-leak",
            }])
        with self.assertRaises(HTTPError) as noncanonical:
            self.request("/api/owner/runtime/supervisor/runs", headers={
                "Authorization": "Bearer " + self.memory_owner_token})
        self.assertEqual(noncanonical.exception.code, 403)
        headers = {"Authorization": "Bearer " + self.owner_session}
        with self.request("/api/owner/runtime/supervisor/runs", headers=headers) as response:
            payload = json.loads(response.read())
        self.assertEqual(payload[0]["request_id"], "tick-http-1")
        self.assertNotIn("access_token", payload[0])
        self.assertNotIn("access_token", payload[0]["result"])
        self.assertNotIn("environment", payload[0]["result"])
        self.assertNotIn("access_token", payload[0]["result"]["results"][0])
        self.assertEqual(payload[0]["result"]["results"][0]["run_id"], "a" * 32)

    def test_owner_executive_telemetry_http_filters_untrusted_nested_fields(self):
        self.server.runtime_host["executive_telemetry"] = SimpleNamespace(
            snapshot=lambda *, owner_token: {
                "principal_id": "JARVIS",
                "owner_id": "FGT",
                "observed_at": "2026-12-06T00:00:00Z",
                "freshness_seconds": 60,
                "access_token": "must-not-leak",
                "sources": {
                    "runtime": {
                        "source": "RuntimeHostLifecycle.status",
                        "status": "VERIFIED",
                        "value": {
                            "state": "READY",
                            "ready": True,
                            "process_session_id": "must-not-leak",
                            "environment": {"SECRET": "must-not-leak"},
                        },
                        "owner_token": "must-not-leak",
                    }
                },
            })
        headers = {"Authorization": "Bearer " + self.owner_session}
        with self.request("/api/owner/executive/telemetry", headers=headers) as response:
            payload = json.loads(response.read())
        self.assertNotIn("access_token", payload)
        self.assertNotIn("owner_token", payload["sources"]["runtime"])
        self.assertNotIn("process_session_id", payload["sources"]["runtime"]["value"])
        self.assertNotIn("environment", payload["sources"]["runtime"]["value"])
        self.assertEqual(payload["sources"]["runtime"]["value"]["state"], "READY")

    def test_owner_service_status_endpoint_is_read_only_and_authenticated(self):
        manager=self.server.runtime_host["process_manager"]
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/runtime/service-status")
        self.assertEqual(unauthenticated.exception.code,401)
        self.assertEqual(manager.calls,0)
        headers={"Authorization":"Bearer "+self.owner_session}
        with self.request("/api/owner/runtime/service-status",headers=headers) as response:
            payload=json.loads(response.read())
        self.assertTrue(payload["read_only"])
        self.assertFalse(payload["service_control_commands_issued"])
        self.assertEqual(payload["process_manager"]["state"],"STOPPED")
        self.assertNotIn("access_token",payload["process_manager"])
        self.assertNotIn("environment",payload["process_manager"])
        self.assertNotIn("checks",payload["process_manager"])
        self.assertNotIn("main_pid",payload["process_manager"])
        self.assertEqual(manager.calls,1)

    def test_owner_retention_preview_endpoint_is_read_only_and_authenticated(self):
        operations=self.server.runtime_host["operations"]
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/runtime/retention-preview")
        self.assertEqual(unauthenticated.exception.code,401)
        self.assertEqual(operations.calls,0)
        headers={"Authorization":"Bearer "+self.owner_session}
        with self.request("/api/owner/runtime/retention-preview?limit=10",headers=headers) as response:
            payload=json.loads(response.read())
        self.assertTrue(payload["read_only"])
        self.assertFalse(payload["mutations_performed"])
        self.assertEqual(payload["mailbox"]["payloads_eligible"],2)
        self.assertEqual(operations.calls,1)

    def test_owner_resource_budget_alert_policy_and_evaluation_http(self):
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/resource-budgets/alerts?period=2026-11-25")
        self.assertEqual(unauthenticated.exception.code,401)
        headers={"Authorization":"Bearer "+self.owner_session,"Content-Type":"application/json"}
        with self.request_json("/api/owner/resource-budgets/set",{
            "dimension":"provider","scope_id":"local-model","period":"2026-11-25","max_units":100
        },token=self.owner_session) as response:
            configured=json.loads(response.read())
        self.assertEqual(configured["max_units"],100)
        with self.request_json("/api/owner/resource-budgets/alert-policy",{
            "dimension":"provider","scope_id":"local-model","period":"2026-11-25",
            "warning_percent":70,"critical_percent":90
        },token=self.owner_session) as response:
            policy=json.loads(response.read())
        self.assertEqual(policy["warning_percent"],70)
        with self.request("/api/owner/resource-budgets/alerts?period=2026-11-25",
            headers={"Authorization":"Bearer "+self.owner_session}) as response:
            report=json.loads(response.read())
        alert=next(item for item in report["alerts"] if item["scope_id"]=="local-model")
        self.assertEqual(alert["level"],"NORMAL")
        self.assertTrue(report["read_only"])

    def test_owner_can_inspect_and_evidence_reconcile_outstanding_resource_reservations(self):
        self.resource_budgets.set_limit(owner_id="owner",dimension="tool",
            scope_id="browser",period="2026-11-25",max_units=20)
        self.resource_budgets.reserve_auxiliary(request_id="interrupted-http-budget",
            actor_id="mail-sender",dimension="tool",scope_id="browser",
            correlation_id="mission-http",period="2026-11-25",estimated_units=7)
        with self.request("/api/owner/resource-budgets/outstanding?period=2026-11-25",
            headers={"Authorization":"Bearer "+self.owner_session}) as response:
            pending=json.loads(response.read())
        self.assertEqual(pending["count"],1)
        self.assertEqual(pending["reservations"][0]["request_id"],"interrupted-http-budget")
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/resource-budgets/outstanding")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.request_json("/api/owner/resource-budgets/reconcile",{
            "reservation_type":"AUXILIARY","request_id":"interrupted-http-budget",
            "disposition":"RELEASE_CONFIRMED_UNUSED",
            "evidence_ref":"provider-audit:request-never-sent"
        },token=self.owner_session) as response:
            reconciled=json.loads(response.read())
        self.assertEqual(reconciled["status"],"RELEASED")
        with self.request("/api/owner/resource-budgets/outstanding?period=2026-11-25",
            headers={"Authorization":"Bearer "+self.owner_session}) as response:
            after=json.loads(response.read())
        self.assertNotIn("interrupted-http-budget",
            {item["request_id"] for item in after["reservations"]})




    def test_revoked_owner_session_cannot_change_resource_budget_configuration(self):
        token=self.server.owner_sessions.issue()
        self.server.owner_sessions.revoke(token)
        with self.assertRaises(HTTPError) as limit_denied:
            self.request_json("/api/owner/resource-budgets/set",{
                "dimension":"tool","scope_id":"revoked-config","period":"2026-11-25","max_units":10
            },token=token)
        self.assertEqual(limit_denied.exception.code,401)
        with self.assertRaises(HTTPError) as alert_denied:
            self.request_json("/api/owner/resource-budgets/alert-policy",{
                "dimension":"tool","scope_id":"existing-config","period":"2026-11-25",
                "warning_percent":70,"critical_percent":90
            },token=token)
        self.assertEqual(alert_denied.exception.code,401)
        with sqlite3.connect(self.database) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM resource_budget_limits WHERE scope_id='revoked-config'").fetchone())

    def test_revoked_owner_session_cannot_reconcile_resource_budget_reservation(self):
        self.resource_budgets.set_limit(owner_id="owner",dimension="tool",
            scope_id="revoked-owner-test",period="2026-11-25",max_units=10)
        self.resource_budgets.reserve_auxiliary(request_id="revoked-owner-budget",
            actor_id="mail-sender",dimension="tool",scope_id="revoked-owner-test",
            correlation_id="mission-http",period="2026-11-25",estimated_units=3)
        token=self.server.owner_sessions.issue()
        self.server.owner_sessions.revoke(token)
        with self.assertRaises(HTTPError) as denied:
            self.request_json("/api/owner/resource-budgets/reconcile",{
                "reservation_type":"AUXILIARY","request_id":"revoked-owner-budget",
                "disposition":"RELEASE_CONFIRMED_UNUSED","evidence_ref":"incident:revoked-owner"
            },token=token)
        self.assertEqual(denied.exception.code,401)
        with sqlite3.connect(self.database) as db:
            status=db.execute("SELECT status FROM resource_dimension_reservations WHERE request_id=?",
                ("revoked-owner-budget",)).fetchone()[0]
        self.assertEqual(status,"RESERVED")

    def test_owner_http_action_reconciliation_resolves_tool_budget_and_never_replays(self):
        headers={"Authorization":"Bearer "+self.owner_session}
        with self.request("/api/owner/runtime/actions/unresolved",headers=headers) as response:
            pending=json.loads(response.read())
        self.assertEqual(len(pending),1)
        self.assertEqual(pending[0]["idempotency_key"],"http-action-key-001")
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request("/api/owner/runtime/actions/unresolved")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.request_json("/api/owner/runtime/actions/reconcile",{
            "agent_id":"mail-sender","idempotency_key":"http-action-key-001",
            "decision":"CONFIRMED_NOT_EXECUTED","evidence_ref":"provider-audit:no-request"
        },token=self.owner_session) as response:
            result=json.loads(response.read())
        self.assertEqual(result["status"],"RECONCILED_NOT_EXECUTED")
        self.assertEqual(result["budget_disposition"],"RELEASED")
        action_budget_id="tool:"+hashlib.sha256(b"mail-sender:http-action-key-001").hexdigest()
        with sqlite3.connect(self.database) as db:
            budget=db.execute("SELECT status FROM resource_dimension_reservations WHERE request_id=?",
                (action_budget_id,)).fetchone()
        self.assertEqual(budget,("RELEASED",))
        with self.request("/api/owner/runtime/actions/history?agent_id=mail-sender&idempotency_key=http-action-key-001",
            headers=headers) as response:
            history=json.loads(response.read())
        self.assertEqual(history[0]["decision"],"CONFIRMED_NOT_EXECUTED")



    def test_revoked_owner_session_cannot_access_action_reconciliation_endpoints(self):
        token=self.server.owner_sessions.issue()
        self.server.owner_sessions.revoke(token)
        headers={"Authorization":"Bearer "+token}
        with self.assertRaises(HTTPError) as unresolved:
            self.request("/api/owner/runtime/actions/unresolved",headers=headers)
        self.assertEqual(unresolved.exception.code,401)
        with self.assertRaises(HTTPError) as history:
            self.request("/api/owner/runtime/actions/history?agent_id=mail-sender&idempotency_key=http-action-key-001",
                headers=headers)
        self.assertEqual(history.exception.code,401)
        with self.assertRaises(HTTPError) as reconcile:
            self.request_json("/api/owner/runtime/actions/reconcile",{
                "agent_id":"mail-sender","idempotency_key":"http-action-key-001",
                "decision":"CONFIRMED_NOT_EXECUTED","evidence_ref":"provider-audit:no-request"
            },token=token)
        self.assertEqual(reconcile.exception.code,401)
        with sqlite3.connect(self.database) as db:
            status=db.execute("SELECT status FROM runtime_action_requests WHERE idempotency_key=?",
                ("http-action-key-001",)).fetchone()[0]
        self.assertEqual(status,"UNCERTAIN")


    def test_task_and_supervisor_reconciliation_routes_use_owner_session_apis(self):
        from types import SimpleNamespace
        calls=[]
        def record(kind):
            def invoke(**kwargs):
                calls.append((kind,kwargs))
                return {"kind":kind,"status":"RECONCILED"}
            return invoke
        self.server.runtime_host["scheduler"]=SimpleNamespace(owner_id="owner",
            owner_release_after_reconciliation_authenticated=record("task"))
        self.server.runtime_host["supervisor"]=SimpleNamespace(owner_id="owner",
            resolve_interrupted_authenticated=record("supervisor"))
        task_payload={"task_id":"task-http","decision":"CANCEL",
            "evidence_refs":["owner:task:evidence"],
            "uncertain_side_effects_disposition":"HOLD_FOR_MANUAL_REVIEW"}
        with self.request_json("/api/owner/tasks/reconcile-expired",task_payload,
            token=self.owner_session) as response:
            self.assertEqual(json.loads(response.read())["kind"],"task")
        supervisor_payload={"request_id":"tick-http","decision":"CLOSE_WITHOUT_REPLAY",
            "evidence_refs":["owner:tick:evidence"],
            "uncertain_side_effects_disposition":None}
        with self.request_json("/api/owner/runtime/reconcile",supervisor_payload,
            token=self.owner_session) as response:
            self.assertEqual(json.loads(response.read())["kind"],"supervisor")
        self.assertEqual([kind for kind,_ in calls],["task","supervisor"])
        self.assertTrue(all(call[1]["owner_sessions"] is self.server.owner_sessions for call in calls))
        revoked=self.server.owner_sessions.issue()
        self.server.owner_sessions.revoke(revoked)
        with self.assertRaises(HTTPError) as task_denied:
            self.request_json("/api/owner/tasks/reconcile-expired",task_payload,token=revoked)
        self.assertEqual(task_denied.exception.code,401)
        with self.assertRaises(HTTPError) as supervisor_denied:
            self.request_json("/api/owner/runtime/reconcile",supervisor_payload,token=revoked)
        self.assertEqual(supervisor_denied.exception.code,401)
        self.assertEqual(len(calls),2)

    def test_key_rotation_reconciliation_route_is_fgt_only_and_dispatches_by_phase(self):
        from types import SimpleNamespace
        calls=[]
        def record(phase):
            def invoke(**kwargs):
                calls.append((phase,kwargs))
                return {"phase":phase,"accepted":True}
            return invoke
        coordinator=SimpleNamespace(owner_id="FGT",
            reconcile_interrupted_stage=record("stage"),
            reconcile_interrupted_activation=record("activation"),
            reconcile_interrupted_restart=record("restart"))
        self.server.runtime_host["key_rotation"]=coordinator
        base={"operation_id":"rotation-http","observed_outcome":"UNKNOWN",
              "evidence_refs":["http:process-manager:status"]}
        with self.assertRaises(HTTPError) as unauthenticated:
            self.request_json("/api/owner/runtime/reconcile-key-rotation",
                {**base,"phase":"restart"},token="")
        self.assertEqual(unauthenticated.exception.code,401)
        with self.assertRaises(HTTPError) as non_fgt_owner:
            self.request_json("/api/owner/runtime/reconcile-key-rotation",
                {**base,"phase":"restart"},token=self.owner_session)
        self.assertEqual(non_fgt_owner.exception.code,403)
        with self.request_json("/api/owner/runtime/reconcile-key-rotation",
            {**base,"phase":"stage","observed_outcome":"FOUND",
             "secret_version":"v-staged-http"},token=self.memory_owner_token) as response:
            self.assertEqual(json.loads(response.read())["phase"],"stage")
        with self.request_json("/api/owner/runtime/reconcile-key-rotation",
            {**base,"phase":"activation"},token=self.memory_owner_token) as response:
            self.assertEqual(json.loads(response.read())["phase"],"activation")
        with self.request_json("/api/owner/runtime/reconcile-key-rotation",
            {**base,"phase":"restart"},token=self.memory_owner_token) as response:
            self.assertEqual(json.loads(response.read())["phase"],"restart")
        self.assertEqual([item[0] for item in calls],["stage","activation","restart"])
        self.assertEqual(calls[0][1]["secret_version"],"v-staged-http")
        with self.assertRaises(HTTPError) as extra_field:
            self.request_json("/api/owner/runtime/reconcile-key-rotation",
                {**base,"phase":"restart","secret_version":"unexpected"},
                token=self.memory_owner_token)
        self.assertEqual(extra_field.exception.code,400)



    def test_owner_context_administration_routes_use_matching_fgt_authority(self):
        self.contexts.publish_authenticated(owner_sessions=self.memory_owner_sessions,owner_session=self.memory_owner_token,context_ref="ctx:http-admin",
            department="research",compartment="PUBLIC",data_class="INTERNAL",
            allowed_agents=["research-agent"],source_ref="source:http-admin",
            source_hash=hashlib.sha256(b"http-admin-source").hexdigest(),
            provenance={"origin":"test-fixture"},content="Context administration fixture")
        token=self.memory_owner_token
        with self.request_json("/api/owner/context/compartment-policy",{
            "department":"research","compartment":"PUBLIC",
            "allowed_agents":["research-agent"],
            "allowed_data_classes":["PUBLIC","INTERNAL"]
        },token=token) as response:
            policy=json.loads(response.read())
        self.assertTrue(policy["enabled"])
        with self.request_json("/api/owner/context/legal-hold/place",{
            "context_ref":"ctx:http-admin","hold_ref":"hold:http-admin",
            "reason_ref":"legal:preserve"
        },token=token) as response:
            self.assertEqual(json.loads(response.read())["state"],"ACTIVE")
        with self.request_json("/api/owner/context/legal-hold/release",{
            "context_ref":"ctx:http-admin","hold_ref":"hold:http-admin",
            "release_ref":"legal:release"
        },token=token) as response:
            self.assertEqual(json.loads(response.read())["state"],"RELEASED")
        with self.request_json("/api/owner/context/export",{
            "context_ref":"ctx:http-admin"
        },token=token) as response:
            exported=json.loads(response.read())
        self.assertEqual(exported["content"],"Context administration fixture")
        with self.request_json("/api/owner/context/retention/preview",{},token=token) as response:
            self.assertTrue(json.loads(response.read())["read_only"])
        with self.request_json("/api/owner/context/legacy/inventory",{},token=token) as response:
            self.assertIn("legacy_count",json.loads(response.read()))
        revoked=self.memory_owner_sessions.issue()
        self.memory_owner_sessions.revoke(revoked)
        with self.assertRaises(HTTPError) as denied:
            self.request_json("/api/owner/context/compartment-policy",{
                "department":"research","compartment":"REVOKED",
                "allowed_agents":["research-agent"],"allowed_data_classes":["PUBLIC"]
            },token=revoked)
        self.assertEqual(denied.exception.code,401)
        with sqlite3.connect(self.database) as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM context_compartment_policies WHERE compartment='REVOKED'").fetchone())



    def test_owner_mailbox_retention_route_revalidates_owner_inside_sweep_transaction(self):
        from datetime import datetime, timezone
        from unittest.mock import patch
        with patch("wi.mailbox._utc_now",return_value=datetime(2020,1,1,tzinfo=timezone.utc)):
            message=self.mailbox.send(sender_token=self.agent_tokens["mail-sender"],
                recipient_id="mail-recipient",subject="Retention fixture",body="Expired payload",
                idempotency_key="http-retention-auth")
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE agent_messages SET status='EXPIRED' WHERE message_id=?",
                (message["message_id"],))
        original=self.server.owner_sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            if _connection is not None:
                observed.append(_connection.in_transaction)
            return original(value,_connection=_connection)
        self.server.owner_sessions.verify=verify_in_transaction
        with self.request_json("/api/owner/mailbox/retention-sweep",{"limit":10},
            token=self.owner_session) as response:
            result=json.loads(response.read())
        self.assertEqual(result["payloads_erased"],1)
        self.assertEqual(observed,[True])
        revoked=self.server.owner_sessions.issue()
        original(revoked)
        self.server.owner_sessions.revoke(revoked)
        with self.assertRaises(HTTPError) as denied:
            self.request_json("/api/owner/mailbox/retention-sweep",{"limit":10},token=revoked)
        self.assertEqual(denied.exception.code,401)



    def test_runtime_host_attach_wires_only_matching_research_reviewer_authority(self):
        sessions = object()
        owner_sessions = object()
        database = "/tmp/wi-reviewer-test.sqlite3"
        reviewer = SimpleNamespace(
            database=database,
            owner_id="FGT",
            runtime_sessions=sessions,
            owner_sessions=owner_sessions,
        )
        research = SimpleNamespace(database=database, owner_id="FGT", owner_sessions=owner_sessions)
        server = SimpleNamespace(
            runtime_host=None,
            database=database,
            owner_sessions=owner_sessions,
            verify_principal=lambda token: {"actor_id": "FGT", "role": "OWNER"},
            coordination=SimpleNamespace(owner_id="FGT", verify_token=None),
            research_intelligence=research,
        )
        host = {"sessions": sessions, "owner_sessions": owner_sessions,
                "reviewer_authority": reviewer, "agent_ids": []}
        with patch("wi.mission_control.OwnerCoordinationBridge", return_value=object()):
            result = attach_runtime_host(server, host)
        self.assertIs(research.reviewer_authority, reviewer)
        self.assertIs(server.runtime_host, host)
        self.assertEqual(result["status"], "PREPARED_NOT_STARTED")

    def test_runtime_host_attach_rejects_split_research_reviewer_database(self):
        sessions = object()
        owner_sessions = object()
        database = "/tmp/wi-reviewer-test.sqlite3"
        reviewer = SimpleNamespace(
            database="/tmp/other-wi.sqlite3",
            owner_id="FGT",
            runtime_sessions=sessions,
            owner_sessions=owner_sessions,
        )
        server = SimpleNamespace(
            runtime_host=None,
            database=database,
            owner_sessions=owner_sessions,
            verify_principal=lambda token: {"actor_id": "FGT", "role": "OWNER"},
            coordination=SimpleNamespace(owner_id="FGT", verify_token=None),
            research_intelligence=SimpleNamespace(
                database=database, owner_id="FGT", owner_sessions=owner_sessions
            ),
        )
        with patch("wi.mission_control.OwnerCoordinationBridge", return_value=object()):
            with self.assertRaises(RuntimeError):
                attach_runtime_host(server, {"sessions": sessions, "owner_sessions": owner_sessions,
                                             "reviewer_authority": reviewer, "agent_ids": []})
        self.assertFalse(hasattr(server.research_intelligence, "reviewer_authority"))


    def test_runtime_host_attach_binds_existing_graph_facade_and_decision_journal(self):
        sessions = object()
        owner_sessions = object()
        database = "/tmp/wi-institutional-test.sqlite3"
        graph_access = SimpleNamespace(
            graph=SimpleNamespace(database=database),
            owner_sessions=owner_sessions,
        )
        journal = SimpleNamespace(database=database, runtime_sessions=sessions)
        server = SimpleNamespace(
            runtime_host=None,
            database=database,
            owner_sessions=owner_sessions,
            verify_principal=lambda token: {"actor_id": "FGT", "role": "OWNER"},
            coordination=SimpleNamespace(owner_id="FGT", verify_token=None),
        )
        host = {
            "sessions": sessions,
            "owner_sessions": owner_sessions,
            "institutional_graph_access": graph_access,
            "decision_journal": journal,
            "agent_ids": [],
        }
        with patch("wi.mission_control.OwnerCoordinationBridge", return_value=object()):
            attach_runtime_host(server, host)
        self.assertIs(server.institutional_graph_access, graph_access)
        self.assertIs(server.decision_journal, journal)
        self.assertIs(server.runtime_host, host)

    def test_runtime_host_attach_rejects_decision_journal_authority_substitution_without_partial_mutation(self):
        sessions = object()
        owner_sessions = object()
        database = "/tmp/wi-institutional-test.sqlite3"
        journal = SimpleNamespace(database=database, runtime_sessions=object())
        verifier = lambda token: {"actor_id": "FGT", "role": "OWNER"}
        coordination = SimpleNamespace(owner_id="FGT", verify_token=None)
        server = SimpleNamespace(
            runtime_host=None, database=database, owner_sessions=owner_sessions,
            verify_principal=verifier, coordination=coordination,
        )
        with patch("wi.mission_control.OwnerCoordinationBridge", return_value=object()):
            with self.assertRaisesRegex(RuntimeError, "exact RuntimeHost SessionAuthority"):
                attach_runtime_host(server, {
                    "sessions": sessions, "owner_sessions": owner_sessions,
                    "decision_journal": journal, "agent_ids": [],
                })
        self.assertIsNone(server.runtime_host)
        self.assertIs(server.verify_principal, verifier)
        self.assertIsNone(coordination.verify_token)
        self.assertFalse(hasattr(server, "decision_journal"))

    def test_runtime_host_attach_rejects_graph_identity_mismatch_without_partial_mutation(self):
        sessions = object()
        owner_sessions = object()
        database = "/tmp/wi-institutional-test.sqlite3"
        graph_access = SimpleNamespace(
            graph=SimpleNamespace(database="/tmp/other-wi.sqlite3"),
            owner_sessions=owner_sessions,
        )
        verifier = lambda token: {"actor_id": "FGT", "role": "OWNER"}
        coordination = SimpleNamespace(owner_id="FGT", verify_token=None)
        server = SimpleNamespace(
            runtime_host=None,
            database=database,
            owner_sessions=owner_sessions,
            verify_principal=verifier,
            coordination=coordination,
        )
        with patch("wi.mission_control.OwnerCoordinationBridge", return_value=object()):
            with self.assertRaises(RuntimeError):
                attach_runtime_host(server, {
                    "sessions": sessions,
                    "owner_sessions": owner_sessions,
                    "institutional_graph_access": graph_access,
                    "agent_ids": [],
                })
        self.assertIsNone(server.runtime_host)
        self.assertIs(server.verify_principal, verifier)
        self.assertIsNone(coordination.verify_token)
        self.assertFalse(hasattr(server, "institutional_graph_access"))


    def test_runtime_host_attach_rejects_research_owner_authority_substitution_without_partial_mutation(self):
        sessions = object()
        canonical_owner_sessions = object()
        substituted_owner_sessions = object()
        database = "/tmp/wi-research-owner-test.sqlite3"
        reviewer = SimpleNamespace(
            database=database,
            owner_id="FGT",
            runtime_sessions=sessions,
            owner_sessions=canonical_owner_sessions,
        )
        research = SimpleNamespace(
            database=database,
            owner_id="FGT",
            owner_sessions=substituted_owner_sessions,
        )
        verifier = lambda token: {"actor_id": "FGT", "role": "OWNER"}
        coordination = SimpleNamespace(owner_id="FGT", verify_token=None)
        server = SimpleNamespace(
            runtime_host=None,
            database=database,
            owner_sessions=canonical_owner_sessions,
            verify_principal=verifier,
            coordination=coordination,
            research_intelligence=research,
        )
        with patch("wi.mission_control.OwnerCoordinationBridge", return_value=object()):
            with self.assertRaisesRegex(RuntimeError, "ResearchIntelligence must use Mission Control's canonical database"):
                attach_runtime_host(server, {
                    "sessions": sessions,
                    "owner_sessions": canonical_owner_sessions,
                    "reviewer_authority": reviewer,
                    "agent_ids": [],
                })
        self.assertIsNone(server.runtime_host)
        self.assertIs(server.verify_principal, verifier)
        self.assertIsNone(coordination.verify_token)
        self.assertFalse(hasattr(research, "reviewer_authority"))

    def test_runtime_host_attach_rejects_knowledge_owner_authority_substitution_without_partial_mutation(self):
        sessions = object()
        canonical_owner_sessions = object()
        substituted_owner_sessions = object()
        database = "/tmp/wi-knowledge-owner-test.sqlite3"
        knowledge = SimpleNamespace(
            database=database,
            owner_id="FGT",
            owner_sessions=substituted_owner_sessions,
        )
        verifier = lambda token: {"actor_id": "FGT", "role": "OWNER"}
        coordination = SimpleNamespace(owner_id="FGT", verify_token=None)
        server = SimpleNamespace(
            runtime_host=None,
            database=database,
            owner_sessions=canonical_owner_sessions,
            knowledge=knowledge,
            verify_principal=verifier,
            coordination=coordination,
        )
        with self.assertRaisesRegex(RuntimeError, "KnowledgeStore must use"):
            attach_runtime_host(server, {
                "sessions": sessions,
                "owner_sessions": canonical_owner_sessions,
                "agent_ids": [],
            })
        self.assertIsNone(server.runtime_host)
        self.assertIs(server.verify_principal, verifier)
        self.assertIsNone(coordination.verify_token)

    def test_runtime_host_attach_checks_research_owner_authority_even_without_reviewer_service(self):
        sessions = object()
        canonical_owner_sessions = object()
        database = "/tmp/wi-research-owner-no-reviewer-test.sqlite3"
        research = SimpleNamespace(
            database=database,
            owner_id="FGT",
            owner_sessions=object(),
        )
        verifier = lambda token: {"actor_id": "FGT", "role": "OWNER"}
        coordination = SimpleNamespace(owner_id="FGT", verify_token=None)
        server = SimpleNamespace(
            runtime_host=None,
            database=database,
            owner_sessions=canonical_owner_sessions,
            verify_principal=verifier,
            coordination=coordination,
            research_intelligence=research,
        )
        with self.assertRaisesRegex(RuntimeError, "ResearchIntelligence must use"):
            attach_runtime_host(server, {
                "sessions": sessions,
                "owner_sessions": canonical_owner_sessions,
                "agent_ids": [],
            })
        self.assertIsNone(server.runtime_host)
        self.assertIs(server.verify_principal, verifier)
        self.assertIsNone(coordination.verify_token)

    def test_runtime_host_attach_rejects_knowledge_database_substitution_without_partial_mutation(self):
        sessions = object()
        owner_sessions = object()
        database = "/tmp/wi-canonical-knowledge-test.sqlite3"
        knowledge = SimpleNamespace(
            database="/tmp/wi-other-knowledge-test.sqlite3",
            owner_id="FGT",
            owner_sessions=owner_sessions,
        )
        verifier = lambda token: {"actor_id": "FGT", "role": "OWNER"}
        coordination = SimpleNamespace(owner_id="FGT", verify_token=None)
        server = SimpleNamespace(
            runtime_host=None, database=database, owner_sessions=owner_sessions,
            knowledge=knowledge, verify_principal=verifier, coordination=coordination,
        )
        with self.assertRaisesRegex(RuntimeError, "KnowledgeStore must use Mission Control's canonical database"):
            attach_runtime_host(server, {
                "sessions": sessions, "owner_sessions": owner_sessions, "agent_ids": [],
            })
        self.assertIsNone(server.runtime_host)
        self.assertIs(server.verify_principal, verifier)
        self.assertIsNone(coordination.verify_token)

    def test_runtime_host_attach_rejects_research_database_substitution_without_reviewer_service(self):
        sessions = object()
        owner_sessions = object()
        database = "/tmp/wi-canonical-research-test.sqlite3"
        research = SimpleNamespace(
            database="/tmp/wi-other-research-test.sqlite3",
            owner_id="FGT",
            owner_sessions=owner_sessions,
        )
        verifier = lambda token: {"actor_id": "FGT", "role": "OWNER"}
        coordination = SimpleNamespace(owner_id="FGT", verify_token=None)
        server = SimpleNamespace(
            runtime_host=None, database=database, owner_sessions=owner_sessions,
            research_intelligence=research, verify_principal=verifier, coordination=coordination,
        )
        with self.assertRaisesRegex(RuntimeError, "ResearchIntelligence must use Mission Control's canonical database"):
            attach_runtime_host(server, {
                "sessions": sessions, "owner_sessions": owner_sessions, "agent_ids": [],
            })
        self.assertIsNone(server.runtime_host)
        self.assertIs(server.verify_principal, verifier)
        self.assertIsNone(coordination.verify_token)


    def test_runtime_host_attach_wires_real_research_reviewer_authority_and_shared_sessions(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "wi.sqlite"
            owner_sessions = OwnerSessionAuthority(b"o" * 32, database, owner_id="FGT")
            runtime_sessions = SessionAuthority(
                b"r" * 32,
                [AgentPrincipal("researcher-1", "v1", ("research",), ("evidence-review",))],
                database,
            )
            reviewer = OwnerGrantedReviewerAuthority(
                database,
                owner_sessions=owner_sessions,
                runtime_sessions=runtime_sessions,
                owner_id="FGT",
            )
            research = ResearchIntelligence(
                database,
                EventLedger(database),
                owner_id="FGT",
                owner_sessions=owner_sessions,
            )
            verifier = lambda token: {"actor_id": "FGT", "role": "OWNER"}
            coordination = SimpleNamespace(owner_id="FGT", verify_token=None)
            server = SimpleNamespace(
                runtime_host=None,
                database=str(database),
                owner_sessions=owner_sessions,
                verify_principal=verifier,
                coordination=coordination,
                research_intelligence=research,
            )
            host = {
                "sessions": runtime_sessions,
                "owner_sessions": owner_sessions,
                "reviewer_authority": reviewer,
                "agent_ids": ["researcher-1"],
            }
            with patch("wi.mission_control.OwnerCoordinationBridge", return_value=object()):
                result = attach_runtime_host(server, host)

            self.assertIs(research.reviewer_authority, reviewer)
            self.assertIs(reviewer.owner_sessions, owner_sessions)
            self.assertIs(reviewer.runtime_sessions, runtime_sessions)
            self.assertEqual(Path(reviewer.database).resolve(), database.resolve())
            self.assertEqual("PREPARED_NOT_STARTED", result["status"])
            self.assertFalse(result["workers_started"])

if __name__ == "__main__":
    unittest.main()