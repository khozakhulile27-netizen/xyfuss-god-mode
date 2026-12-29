import ast
import traceback
import getpass
import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from core.service_registry import ServiceRegistry
from core.lifestory_bridge import LifeStoryBridge
from core.gallery_discovery import GalleryDiscovery
from core.lifestory_photo_import_service import LifeStoryPhotoImportService
from core.lifestory_production_service import LifeStoryProductionService
from core.event_bus import EventBus
from core.memory import Memory
from core.project_tracker import ProjectTracker
from core.project_registry import ProjectRegistry
from core.project_workspace_manager import ProjectWorkspaceManager
from core.multi_file_change_engine import MultiFileChangeEngine
from core.web_app_scaffold import WebAppScaffoldBuilder
from core.project_verification import ProjectVerificationEngine
from core.project_preview_runtime import ProjectPreviewRuntime
from core.isolated_project_runner import IsolatedProjectRunner
from core.project_intake import ProjectIntake
from core.guardian import Guardian
from core.backup_manager import BackupManager
from core.audit_log import AuditLog
from core.kaggle_adapter import KaggleAdapter
from core.authentication import AuthenticationService
from core.client_identity_service import ClientIdentityService
from core.authorization_policy import AuthorizationPolicy
from core.task_activity_store import TaskActivityStore
from core.challenge_registry import ChallengeRegistry
from core.system_integration_report import SystemIntegrationReport
from core.event_history import EventHistory
from core.notification_service import NotificationService
from core.scheduler import Scheduler
from core.plugin_manager import PluginManager
from core.command_center import CommandCenter
from core.intelligence_engine import IntelligenceEngine
from core.intelligence_orchestrator import IntelligenceOrchestrator
from core.coding_work_executor import CodingWorkExecutor
from core.execution_engine import ExecutionEngine
from core.repair_engine import RepairEngine
from core.copilot_bridge import CopilotBridge
from core.evidence_engine import EvidenceEngine
from core.global_source_discovery import GlobalSourceDiscovery
from core.global_source_network import GlobalSourceNetwork
from core.global_source_adapter import GlobalSourceAdapter
from core.global_collector import GlobalCollector
from core.work_requirement_investigator import WorkRequirementInvestigator
from core.global_discovery_coordinator import GlobalDiscoveryCoordinator
from core.global_discovery_processor import GlobalDiscoveryProcessor
from core.global_knowledge_extractor import GlobalKnowledgeExtractor
from core.evidence_evaluator import EvidenceEvaluator
from core.opportunity_delivery_intelligence import OpportunityDeliveryIntelligence
from core.global_knowledge_engine import GlobalKnowledgeEngine
from core.global_learning_pipeline import GlobalLearningPipeline
from core.feature_validator import FeatureValidator
from core.feature_manager import FeatureManager
from core.impact_engine import ImpactEngine
from core.revenue_tracker import RevenueTracker
from core.learning_retriever import LearningRetriever
from core.commerce_opportunity import CommerceOpportunityEngine
from core.commerce_lane_contract import CommerceLaneContract
from core.shopify_commerce_channel import ShopifyCommerceChannel
from core.payment_profile import PaymentProfile
from core.payment_gateway import PaymentGateway
from core.paystack_payment_provider import PaystackPaymentProvider
from core.paystack_payment_gateway import PaystackPaymentGateway
from core.order_store import OrderStore
from core.opportunity_intelligence import OpportunityIntelligence
from core.funding_opportunity_intelligence import FundingOpportunityIntelligence
from core.customer_intelligence import CustomerIntelligence
from core.customer_work_intake import CustomerWorkIntake
from core.lead_generation import LeadGenerationEngine
from core.project_promotion_intelligence import ProjectPromotionIntelligence
from core.owner_report import OwnerReport
from core.capability_registry import CapabilityRegistry
from core.work_service_registry import WorkServiceRegistry
from core.work_service_matcher import WorkServiceMatcher
from core.work_hunter import WorkHunter
from core.job_seeker_registry import JobSeekerRegistry
from core.job_opportunity_bridge import JobOpportunityBridge
from core.no_matric_opportunity_engine import NoMatricOpportunityEngine
from core.opportunity_legitimacy_assessor import OpportunityLegitimacyAssessor
from core.approval_service import ApprovalService
from core.global_grid.control_plane import GlobalGridControlPlane
from core.work_execution_coordinator import WorkExecutionCoordinator
from core.work_execution_policy import WorkExecutionPolicy
from core.work_discovery_policy import WorkDiscoveryPolicy
from core.runtime_authorization import RuntimeAuthorization
from core.runtime_path_policy import RuntimePathPolicy
from core.work_delivery_verifier import WorkDeliveryVerifier
from core.client_delivery_service import ClientDeliveryService
from core.client_requirement_verifier import ClientRequirementVerifier
from core.work_lifecycle_coordinator import WorkLifecycleCoordinator
from core.work_opportunity_discovery import WorkOpportunityDiscovery
from core.work_opportunity_url_discovery import WorkOpportunityURLDiscovery
from core.work_opportunity_search_provider import WorkOpportunitySearchProvider
from core.work_opportunity_discovery_coordinator import WorkOpportunityDiscoveryCoordinator
from core.searxng_search_provider import SearXNGSearchProvider
from core.freelancer_search_provider import FreelancerSearchProvider
from core.arbeitnow_search_provider import ArbeitnowSearchProvider
from core.himalayas_search_provider import HimalayasSearchProvider
from core.failure_analyzer import FailureAnalyzer
from core.stability_manager import StabilityManager
from core.recovery_manager import RecoveryManager
from core.maintenance_monitor import MaintenanceMonitor
from core.maintenance_engine import MaintenanceEngine
from core.runtime_controller import RuntimeController
from core.autonomous_work_orchestrator import AutonomousWorkOrchestrator
from core.autonomous_work_mission_runner import AutonomousWorkMissionRunner
from core.data_profiler import DataProfiler
from core.data_cleaner import DataCleaner
from core.data_validator import DataValidator
from core.data_reconciler import DataReconciler
from core.data_anomaly_detector import DataAnomalyDetector
from core.data_job_orchestrator import DataJobOrchestrator
from core.web_data_extraction_executor import WebDataExtractionExecutor
from core.project_understanding import ProjectUnderstandingEngine
from core.repository_intelligence import RepositoryIntelligence
from core.client_discovery_service import ClientDiscoveryService
from core.github_repository_reader import GitHubRepositoryReader
from core.remote_repository_analyzer import RemoteRepositoryAnalyzer
from core.evolution_architect import EvolutionArchitect
from core.evolution_build_coordinator import EvolutionBuildCoordinator
from core.openai_coding_proposal_provider import OpenAICompatibleCodingProposalProvider
from core.local_coding_model_provider import LocalXyfussCodingModelProvider
from core.configuration import XyfussConfiguration
from core.private_cloud import XyfussPrivateCloud
from core.private_cloud_node import PrivateCloudNodeManager
from tasks.task_manager import TaskManager
from core.agent_catalog import (
    build_default_agent_registry,
    list_default_agent_definitions,
)
from core.agent_coordinator import AgentCoordinator
from core.talent_agent import TalentAgent
from core.education_agent import EducationAgent
from core.central_intelligence import CentralIntelligence
from core.central_agent_mode import CentralAgentModeController
from core.change_proposal_manager import ChangeProposalManager
from core.conversation_gateway import KernelConversationGateway
from core.conversation_intent_planner import ConversationIntentPlanner
from core.kernel_service_router import KernelServiceRouter
from core.research_evidence_agent import ResearchEvidenceAgent
from core.world_information_agent import WorldInformationAgent
from core.specialist_agents import (
    CashAgent,
    HealthAgent,
    PoliticsCivicAgent,
    GuidanceAgent,
    SafetyAgent,
    CodingEngineeringAgent,
    ExecutionDeliveryAgent,
    PaymentRevenueAgent,
    MemoryLearningAgent,
    OpportunityVerificationAgent,
    MarketingAgent,
    CustomerSupportAgent,
)



class XyfussKernel:

    def __init__(self, authentication_path=None):

        print("\n===================================")
        print("     STARTING XYFUSS KERNEL")
        print("===================================\n")

        # -------------------------------------------------
        # SERVICE REGISTRY
        # -------------------------------------------------

        self.registry = ServiceRegistry()
        self.private_cloud = XyfussPrivateCloud(root_path=".")
        self.registry.register("private_cloud", self.private_cloud)
        self.private_cloud_nodes = PrivateCloudNodeManager(self.private_cloud.inspect_host)
        self.registry.register("private_cloud_nodes", self.private_cloud_nodes)
        self.private_cloud_nodes.register_local_node()
        self.registry.register("lifestory_bridge", LifeStoryBridge())
        self.registry.register("gallery_discovery", GalleryDiscovery())
        self.registry.register(
            "lifestory_photo_import", LifeStoryPhotoImportService()
        )
        self.registry.register(
            "lifestory_production", LifeStoryProductionService()
        )
        print("✓ Service Registry")

        # -------------------------------------------------
        # EVENT BUS
        # -------------------------------------------------

        self.event_bus = EventBus()

        self.registry.register(
            "event_bus",
            self.event_bus
        )

        # -------------------------------------------------
        # MEMORY
        # -------------------------------------------------

        self.memory = Memory()

        self.registry.register(
            "memory",
            self.memory
        )

        # -------------------------------------------------
        # PROJECT TRACKER
        # -------------------------------------------------

        self.tracker = ProjectTracker()

        self.registry.register(
            "project_tracker",
            self.tracker
        )

        # -------------------------------------------------
        # AUDIT LOG
        # -------------------------------------------------

        self.audit_log = AuditLog()

        self.registry.register(
            "audit_log",
            self.audit_log
        )

        # Local Kaggle CLI adapter. Credentials remain in the user's
        # local Kaggle CLI credential store/environment; never copy them
        # into XYFUSS configuration, repository files, or audit events.
        self.kaggle_adapter = KaggleAdapter()
        self.registry.register(
            "kaggle_adapter",
            self.kaggle_adapter
        )

        # -------------------------------------------------
        # PROJECT REGISTRY
        # -------------------------------------------------

        self.project_registry = ProjectRegistry(
            audit_log=self.audit_log,
        )

        self.registry.register(
            "project_registry",
            self.project_registry
        )

        # -------------------------------------------------
        # ISOLATED USER-BUILD PROJECT WORKSPACES
        # -------------------------------------------------

        self.project_workspace_manager = ProjectWorkspaceManager(
            root_path="data/user_projects",
            audit_log=self.audit_log,
        )

        self.registry.register(
            "project_workspace_manager",
            self.project_workspace_manager
        )

        # Structured User-Build intake; planning only, no code execution.
        self.project_intake = ProjectIntake(
            workspace_manager=self.project_workspace_manager,
            audit_log=self.audit_log,
        )
        self.registry.register(
            "project_intake",
            self.project_intake
        )

        # Controlled project file changes; does not execute project code.
        self.multi_file_change_engine = MultiFileChangeEngine(
            workspace_manager=self.project_workspace_manager,
            audit_log=self.audit_log,
        )
        self.registry.register(
            "multi_file_change_engine",
            self.multi_file_change_engine
        )

        # Deterministic first web-app scaffold and static verification.
        self.web_app_scaffold_builder = WebAppScaffoldBuilder(
            project_intake=self.project_intake,
            change_engine=self.multi_file_change_engine,
        )
        self.registry.register(
            "web_app_scaffold_builder",
            self.web_app_scaffold_builder
        )
        self.project_verification_engine = ProjectVerificationEngine(
            workspace_manager=self.project_workspace_manager,
            audit_log=self.audit_log,
        )
        self.registry.register(
            "project_verification_engine",
            self.project_verification_engine
        )

        # Local-only static preview; never executes project-supplied code.
        self.project_preview_runtime = ProjectPreviewRuntime(
            workspace_manager=self.project_workspace_manager,
            verification_engine=self.project_verification_engine,
            audit_log=self.audit_log,
        )
        self.registry.register(
            "project_preview_runtime",
            self.project_preview_runtime
        )

        # Docker-backed project command runner. Disabled until a local,
        # digest-pinned XYFUSS_SANDBOX_IMAGE and Docker CLI are configured.
        self.isolated_project_runner = IsolatedProjectRunner(
            workspace_manager=self.project_workspace_manager,
            audit_log=self.audit_log,
        )
        self.registry.register(
            "isolated_project_runner",
            self.isolated_project_runner
        )

        # -------------------------------------------------
        # AUTHENTICATION
        # -------------------------------------------------
        self.authentication = AuthenticationService(
            file_path=authentication_path,
            audit_log=self.audit_log
        )

        self.registry.register(
            "authentication",
            self.authentication
        )

        # Separate client credentials and sessions from owner/operator auth.
        self.client_identity_service = ClientIdentityService(
            file_path=str(Path.cwd() / "data" / "client_identities.json"),
            audit_log=self.audit_log,
        )
        self.registry.register(
            "client_identity_service",
            self.client_identity_service
        )

        # All dashboard/API adapters use trusted server-authenticated principals.
        self.authorization_policy = AuthorizationPolicy(
            audit_log=self.audit_log,
        )
        self.registry.register(
            "authorization_policy",
            self.authorization_policy
        )

        # Durable task events are isolated by task and tenant.
        self.task_activity_store = TaskActivityStore(
            filename=str(Path.cwd() / "data" / "task_activity.jsonl"),
        )
        self.registry.register(
            "task_activity_store",
            self.task_activity_store
        )

        # -------------------------------------------------
        # PERSISTENT CHALLENGE REGISTER
        # -------------------------------------------------
        self.challenge_registry = ChallengeRegistry(
            Path(__file__).resolve().parent.parent / "data" / "challenges.sqlite3"
        )
        self.registry.register(
            "challenge_registry",
            self.challenge_registry
        )

        # Local Kaggle CLI integration; credentials remain outside XYFUSS.
        self.kaggle_adapter = KaggleAdapter()
        self.registry.register("kaggle_adapter", self.kaggle_adapter)
        # Seed known challenge workspaces individually so later additions do not
        # suppress missing records. Existing owner statuses are preserved.
        known_challenges = [
            {
                "title": "Open Agentic Web Hackathon",
                "organiser": "Cognizant",
                "source_url": "https://cognizant-agenticweb.devpost.com/",
                "deadline": "2027-01-11T18:00:00+02:00",
                "summary": "Build and submit a publicly accessible, conforming open-agentic website with network JSON, browser runtime, interactive interface, public HTTPS deployment, judge access, a project description, screenshots and a personally narrated YouTube demo under two minutes.",
                "requirements": [
                    "Public HTTPS website available free of charge and without restriction through judging",
                    "Public conforming agent-network JSON and browser runtime",
                    "Working user/agent interaction interface",
                    "Official full browser conformance and partner/CORS checks",
                    "Project description, public YouTube demo under two minutes, and screenshots"
                ],
                "deliverables": ["Public website URL", "Public network JSON", "Browser runtime", "Project description", "YouTube demo under two minutes", "Website screenshots"]
            },
            {
                "title": "Kaggle — PetFinder.my: AI Fur Good",
                "organiser": "PetFinder.my / Kaggle",
                "source_url": "https://www.kaggle.com/competitions/petfinder-ai-fur-good",
                "deadline": "2027-02-28T23:59:00Z",
                "summary": "Build a working digital fundraising system for animal shelters and rescuers with meaningful data science or machine learning, a reproducible public Kaggle notebook, live project link, write-up, demo and realistic operating-cost evidence.",
                "requirements": [
                    "Working digital fundraising product testable on fresh inputs",
                    "Public Kaggle notebook runs end to end and contains the model/data analysis",
                    "Use permitted datasets; never scrape the live PetFinder website or app",
                    "Digital fundraising only; no physical merchandise, warehousing or delivery logistics",
                    "Validate model with baselines and error analysis; estimate hosting and inference cost per 1000 users"
                ],
                "deliverables": ["Live product link", "Public Kaggle notebook", "Kaggle write-up up to 1500 words", "Cover image and screenshots", "YouTube walkthrough up to three minutes", "Hosting/inference cost estimate"]
            },
            {
                "title": "Novartis — Breast Cancer Progression Prediction",
                "organiser": "Novartis / Kaggle",
                "source_url": "https://www.kaggle.com/competitions/novartis-breastcancer",
                "deadline": "2027-03-18T23:59:00Z",
                "summary": "Develop a reproducible clinical-data model to rank relative risk of earlier breast-cancer progression using permitted early treatment records. This is a competition prediction task, not a clinical decision tool.",
                "requirements": [
                    "Accept official Kaggle competition rules before the entry deadline",
                    "Read official data dictionary, evaluation metric and submission format before modelling",
                    "Use leakage-aware validation and reproducible notebook code",
                    "Respect the competition's code execution/runtime and internet restrictions",
                    "Report metric, subgroup performance, uncertainty and limitations; do not present predictions as medical advice"
                ],
                "deliverables": ["Reproducible Kaggle notebook", "Validated model and error analysis", "Competition-format submission file", "Evidence of successful Kaggle submission"]
            }
        ]
        existing_challenges = {
            item.get("title", "").strip().casefold(): item
            for item in self.challenge_registry.list()
        }
        for challenge in known_challenges:
            existing = existing_challenges.get(challenge["title"].casefold())
            if existing is None and challenge["title"].startswith("Novartis"):
                # Older bootstrap used a longer Novartis title; reuse that row.
                existing = next(
                    (
                        item for item in existing_challenges.values()
                        if "novartis" in item.get("title", "").casefold()
                        and "breast cancer" in item.get("title", "").casefold()
                    ),
                    None,
                )
            if existing is None:
                self.challenge_registry.create(
                    challenge["title"],
                    organiser=challenge["organiser"],
                    source_url=challenge["source_url"],
                    deadline=challenge["deadline"],
                    status="joined",
                    summary=challenge["summary"],
                )
                created = self.challenge_registry.list()
                existing = next(
                    item for item in created
                    if item["title"].casefold() == challenge["title"].casefold()
                )
            # Normalize the legacy Novartis label and fill metadata without
            # overwriting owner progress or evidence.
            changes = {}
            if existing.get("title") != challenge["title"]:
                changes["title"] = challenge["title"]
            for field in ("organiser", "source_url", "deadline", "summary"):
                if not existing.get(field):
                    changes[field] = challenge[field]
            for field in ("requirements", "deliverables"):
                if not existing.get(field):
                    changes[field] = challenge[field]
            if changes:
                self.challenge_registry.update(existing["challenge_id"], **changes)


        # -------------------------------------------------
        # EVENT HISTORY
        # -------------------------------------------------

        self.event_history = EventHistory()

        self.registry.register(
            "event_history",
            self.event_history
        )

        # -------------------------------------------------
        # GUARDIAN
        # -------------------------------------------------

        self.guardian = Guardian(
            audit_log=self.audit_log,
            authentication=self.authentication
        )

        self.registry.register(
            "guardian",
            self.guardian
        )

        self.integrity = self.guardian.integrity

        self.registry.register(
            "integrity_checker",
            self.integrity
        )

        # -------------------------------------------------
        # BACKUP MANAGER
        # -------------------------------------------------

        self.backup = BackupManager()

        self.registry.register(
            "backup_manager",
            self.backup
        )

        # -------------------------------------------------
        # CONFIGURATION
        # -------------------------------------------------

        self.configuration = XyfussConfiguration()

        self.configuration.set_backup_hook(
            self._backup_configuration_change
        )

        self.configuration.set_event_hook(
            self._publish_configuration_event
        )

        self.registry.register(
            "configuration",
            self.configuration
        )

        # -------------------------------------------------
        # TASK MANAGER
        # -------------------------------------------------

        self.task_manager = TaskManager()

        self.registry.register(
            "task_manager",
            self.task_manager
        )

        # -------------------------------------------------
        # NOTIFICATION SERVICE
        # -------------------------------------------------

        self.notifications = NotificationService()

        self.registry.register(
            "notification_service",
            self.notifications
        )

        # -------------------------------------------------
        # APPROVAL SERVICE
        # -------------------------------------------------
        self.approval_service = ApprovalService(
            notification_service=self.notifications,
            audit_log=self.audit_log,
        )

        self.registry.register(
            "approval_service",
            self.approval_service
        )

        # -------------------------------------------------
        # XYFUSS GLOBAL GRID (CONTROL PLANE FOUNDATION)
        # -------------------------------------------------
        # The Grid shares the kernel's approval service. Its own SQLite
        # ledger remains authoritative for node/task/audit state. Dispatch
        # is deliberately disabled until a separately reviewed worker
        # transport and execution sandbox are implemented.
        self.global_grid = GlobalGridControlPlane(
            database_path=Path("data/global_grid.sqlite3"),
            dispatch_enabled=False,
            approval_service=self.approval_service,
            audit_log=self.audit_log,
        )
        # Replay any committed Grid audit events left pending by an earlier
        # interrupted mirror operation. Fail visibly if the audit file is unsafe.
        self.global_grid.flush_audit_outbox()

        self.registry.register(
            "global_grid",
            self.global_grid
        )

        # -------------------------------------------------
        # SCHEDULER
        # -------------------------------------------------

        self.scheduler = Scheduler()

        self.registry.register(
            "scheduler",
            self.scheduler
        )

        # -------------------------------------------------
    # BUILT-IN SCHEDULER JOBS
        # -------------------------------------------------

        self.register_builtin_scheduler_jobs()

        # -------------------------------------------------
        # COMMAND CENTER
        # -------------------------------------------------

        self.command_center = CommandCenter(
            authentication=self.authentication
        )

        self.registry.register(
            "command_center",
            self.command_center
        )

        # -------------------------------------------------
        # PLUGIN MANAGER
        # -------------------------------------------------

        self.plugin_manager = PluginManager()

        self.registry.register(
            "plugin_manager",
            self.plugin_manager
        )

        # -------------------------------------------------
        # INTELLIGENCE ENGINE
        # -------------------------------------------------

        self.intelligence = IntelligenceEngine(
            self.registry
        )

        self.registry.register(
            "intelligence_engine",
            self.intelligence
        )

        # -------------------------------------------------
        # INTELLIGENCE ORCHESTRATOR
        # -------------------------------------------------

        self.intelligence_orchestrator = IntelligenceOrchestrator(
            project_path=".",
            memory_path="data/memory.json",
        )

        self.registry.register(
            "intelligence_orchestrator",
            self.intelligence_orchestrator
        )

        # -------------------------------------------------
        # CONTROLLED EXECUTION / REPAIR SERVICES
        # -------------------------------------------------

        # Reuse the engines already owned by the orchestrator.
        # Do not create duplicate execution or repair engines.
        self.execution_engine = self.intelligence_orchestrator.execution_engine
        self.registry.register(
            "execution_engine",
            self.execution_engine
        )

        self.repair_engine = self.intelligence_orchestrator.repair_engine
        self.registry.register(
            "repair_engine",
            self.repair_engine
        )

        # -------------------------------------------------
        # FEATURE VALIDATOR
        # -------------------------------------------------

        self.feature_validator = FeatureValidator()

        self.registry.register(
            "feature_validator",
            self.feature_validator
        )

        # -------------------------------------------------
        # FEATURE MANAGER
        # -------------------------------------------------

        self.feature_manager = FeatureManager(
            command_center=self.command_center,
            event_bus=self.event_bus,
            registry=self.registry,
            validator=self.feature_validator
        )

        self.registry.register(
            "feature_manager",
            self.feature_manager
        )

        # -------------------------------------------------
        # IMPACT ENGINE
        # -------------------------------------------------

        self.impact_engine = ImpactEngine()

        self.registry.register(
            "impact_engine",
            self.impact_engine
        )

        # -------------------------------------------------
        # REVENUE TRACKER
        # -------------------------------------------------

        self.revenue_tracker = RevenueTracker(
            impact_engine=self.impact_engine,
            event_bus=self.event_bus,
            audit_log=self.audit_log
        )

        self.registry.register(
            "revenue_tracker",
            self.revenue_tracker
        )

        # -------------------------------------------------
        # COMMERCE OPPORTUNITY ENGINE
        # -------------------------------------------------

        self.commerce_opportunity = CommerceOpportunityEngine(
            audit_log=self.audit_log,
            revenue_tracker=self.revenue_tracker,
        )

        self.registry.register(
            "commerce_opportunity",
            self.commerce_opportunity
        )

        # -------------------------------------------------
        # SHOPIFY READ-ONLY COMMERCE CHANNEL
        # -------------------------------------------------

        self.shopify_commerce_channel = ShopifyCommerceChannel()
        self.registry.register(
            "shopify_commerce_channel",
            self.shopify_commerce_channel
        )

        # -------------------------------------------------
        # PAYMENT PROFILE
        # -------------------------------------------------

        self.payment_profile = PaymentProfile()

        self.registry.register(
            "payment_profile",
            self.payment_profile
        )

        # -------------------------------------------------
        # ORDER STORE
        # -------------------------------------------------

        self.order_store = OrderStore()

        self.registry.register(
            "order_store",
            self.order_store
        )

        # -------------------------------------------------
        # PAYMENT GATEWAY
        # -------------------------------------------------

        self.payment_gateway = PaymentGateway(
            payment_profile=self.payment_profile,
            revenue_tracker=self.revenue_tracker,
            notifications=self.notifications,
            audit_log=self.audit_log,
            event_bus=self.event_bus,
            order_store=self.order_store,
        )

        self.registry.register(
            "payment_gateway",
            self.payment_gateway
        )

        # -------------------------------------------------
        # PAYSTACK TEST GATEWAY
        # -------------------------------------------------

        self.paystack_payment_provider = PaystackPaymentProvider()
        self.paystack_payment_gateway = PaystackPaymentGateway(
            provider=self.paystack_payment_provider,
            order_store=self.order_store,
            payment_gateway=self.payment_gateway,
        )
        self.registry.register(
            "paystack_payment_provider", self.paystack_payment_provider
        )
        self.registry.register(
            "paystack_payment_gateway", self.paystack_payment_gateway
        )

        # -------------------------------------------------
        # CAPABILITY REGISTRY
        # -------------------------------------------------

        self.capability_registry = CapabilityRegistry()

        self.registry.register(
            "capability_registry",
            self.capability_registry
        )

        # -------------------------------------------------
        # WORK SERVICE REGISTRY
        # -------------------------------------------------

        self.work_service_registry = WorkServiceRegistry()

        self.registry.register(
            "work_service_registry",
            self.work_service_registry
        )

        self.work_service_matcher = WorkServiceMatcher(
            self.work_service_registry
        )

        self.registry.register(
            "work_service_matcher",
            self.work_service_matcher
        )

        # -------------------------------------------------
        # COMMERCE / SHARED WORK LANE CONTRACT
        # -------------------------------------------------

        self.commerce_lane_contract = CommerceLaneContract(
            commerce_opportunity=self.commerce_opportunity,
            work_service_matcher=self.work_service_matcher,
        )

        self.registry.register(
            "commerce_lane_contract",
            self.commerce_lane_contract
        )

        # -------------------------------------------------
        # WORK EXECUTION POLICY
        # -------------------------------------------------
        self.work_execution_policy = WorkExecutionPolicy(
            configuration=self.configuration,
            work_service_registry=self.work_service_registry
        )
        self.registry.register(
            "work_execution_policy",
            self.work_execution_policy
        )

        # -------------------------------------------------
        # WORK DISCOVERY POLICY
        # -------------------------------------------------

        self.work_discovery_policy = WorkDiscoveryPolicy(
            work_service_registry=self.work_service_registry
        )
        self.registry.register(
            "work_discovery_policy",
            self.work_discovery_policy
        )

        # -------------------------------------------------
        # RUNTIME PATH POLICY
        # -------------------------------------------------
        self.runtime_path_policy = RuntimePathPolicy(
            workspace_path="data/runtime_workspace"
        )
        self.registry.register(
            "runtime_path_policy",
            self.runtime_path_policy
        )

        # -------------------------------------------------
        # CODING WORK EXECUTOR
        # -------------------------------------------------
        self.coding_work_executor = CodingWorkExecutor(
            workspace_path="data/runtime_workspace",
            memory_path="data/memory.json",
            approval_service=self.approval_service,
        )
        self.registry.register(
            "coding_work_executor",
            self.coding_work_executor
        )

        # -------------------------------------------------
        # RUNTIME AUTHORIZATION
        # -------------------------------------------------
        self.runtime_authorization = RuntimeAuthorization(
            configuration=self.configuration,
            work_service_registry=self.work_service_registry,
            audit_log=self.audit_log,
            runtime_path_policy=self.runtime_path_policy,
        )
        self.registry.register(
            "runtime_authorization",
            self.runtime_authorization
        )

        # -------------------------------------------------
        # WORK HUNTER
        # -------------------------------------------------

        self.work_requirement_investigator = WorkRequirementInvestigator()
        self.registry.register(
            "work_requirement_investigator",
            self.work_requirement_investigator,
        )

        self.work_hunter = WorkHunter(
            work_service_registry=self.work_service_registry,
            work_service_matcher=self.work_service_matcher,
            opportunity_intelligence=None,
            collector=None,
            evidence_engine=None,
            approval_service=self.approval_service,
            requirement_investigator=self.work_requirement_investigator,
        )

        self.registry.register(
            "work_hunter",
            self.work_hunter
        )

        # Consent-based employment tracking and fair qualification assessment.
        # The registry is local-only; it does not submit applications or contact employers.
        self.job_seeker_registry = JobSeekerRegistry(
            file_path="data/employment_network.json",
            audit_log=self.audit_log,
        )
        self.registry.register("job_seeker_registry", self.job_seeker_registry)

        self.job_opportunity_bridge = JobOpportunityBridge(
            job_seeker_registry=self.job_seeker_registry,
            work_hunter=self.work_hunter,
        )
        self.registry.register("job_opportunity_bridge", self.job_opportunity_bridge)

        self.no_matric_opportunity_engine = NoMatricOpportunityEngine()
        self.registry.register(
            "no_matric_opportunity_engine", self.no_matric_opportunity_engine
        )

        # -------------------------------------------------
        # COPILOT BRIDGE
        # -------------------------------------------------

        # Use the Kernel's existing CapabilityRegistry.
        # The bridge does not create a second capability system.
        self.copilot_bridge = CopilotBridge(
            capability_registry=self.capability_registry,
            service_registry=self.registry,
            authentication=self.authentication,
            guardian=self.guardian,
            audit_log=self.audit_log
        )
        self.registry.register(
            "copilot_bridge",
            self.copilot_bridge
        )

        # -------------------------------------------------
        # FAILURE ANALYZER
        # -------------------------------------------------

        self.failure_analyzer = FailureAnalyzer()

        self.registry.register(
            "failure_analyzer",
            self.failure_analyzer
        )

        # -------------------------------------------------
        # STABILITY MANAGER
        # -------------------------------------------------

        self.stability = StabilityManager(
            failure_analyzer=self.failure_analyzer
        )

        self.registry.register(
            "stability_manager",
            self.stability
        )

        # -------------------------------------------------
        # RECOVERY MANAGER
        # -------------------------------------------------

        self.recovery = RecoveryManager(
            backup_manager=self.backup,
            stability_manager=self.stability
        )

        self.registry.register(
            "recovery_manager",
            self.recovery
        )

        # -------------------------------------------------
        # MAINTENANCE MONITOR
        # -------------------------------------------------

        self.maintenance = MaintenanceMonitor(
            stability_manager=self.stability,
            recovery_manager=self.recovery,
            registry=self.registry
        )

        self.registry.register(
            "maintenance_monitor",
            self.maintenance
        )

        # -------------------------------------------------
        # GENERAL MAINTENANCE ENGINE
        # -------------------------------------------------

        self.maintenance_engine = MaintenanceEngine(
            registry=self.registry,
            event_bus=self.event_bus,
            audit_log=self.audit_log,
            stability_manager=self.stability
        )

        self.registry.register(
            "maintenance_engine",
            self.maintenance_engine
        )

        # -------------------------------------------------
        # DATA PROFILER
        # -------------------------------------------------

        self.data_profiler = DataProfiler()

        self.registry.register(
            "data_profiler",
            self.data_profiler
        )

        # -------------------------------------------------
        # DATA CLEANER
        # -------------------------------------------------

        self.data_cleaner = DataCleaner()

        self.registry.register(
            "data_cleaner",
            self.data_cleaner
        )

        # -------------------------------------------------
        # DATA VALIDATOR
        # -------------------------------------------------

        self.data_validator = DataValidator()

        self.registry.register(
            "data_validator",
            self.data_validator
        )

        # -------------------------------------------------
        # DATA RECONCILER
        # -------------------------------------------------

        self.data_reconciler = DataReconciler()

        self.registry.register(
            "data_reconciler",
            self.data_reconciler
        )

        # -------------------------------------------------
        # DATA ANOMALY DETECTOR
        # -------------------------------------------------

        self.data_anomaly_detector = DataAnomalyDetector()

        self.registry.register(
            "data_anomaly_detector",
            self.data_anomaly_detector
)

        # -------------------------------------------------
        # DATA JOB ORCHESTRATOR
        # -------------------------------------------------

        self.data_job_orchestrator = DataJobOrchestrator(
            profiler=self.data_profiler,
            cleaner=self.data_cleaner,
            validator=self.data_validator,
            anomaly_detector=self.data_anomaly_detector,
            audit_log=self.audit_log,
        )

        self.registry.register(
            "data_job_orchestrator",
            self.data_job_orchestrator
        )

        # -------------------------------------------------
        # OPPORTUNITY INTELLIGENCE
        # -------------------------------------------------

        self.opportunity_intelligence = OpportunityIntelligence(
            task_manager=self.task_manager,
            revenue_tracker=self.revenue_tracker,
            notifications=self.notifications,
            audit_log=self.audit_log,
            customer_intelligence=None,
        )

        self.registry.register(
            "opportunity_intelligence",
            self.opportunity_intelligence
        )

        # -------------------------------------------------
        # FUNDING OPPORTUNITY INTELLIGENCE
        # -------------------------------------------------

        self.funding_opportunity_intelligence = FundingOpportunityIntelligence()

        self.registry.register(
            "funding_opportunity_intelligence",
            self.funding_opportunity_intelligence
        )

        # -------------------------------------------------
        # CUSTOMER INTELLIGENCE
        # -------------------------------------------------

        self.customer_intelligence = CustomerIntelligence(
            audit_log=self.audit_log,
        )

        self.registry.register(
            "customer_intelligence",
            self.customer_intelligence
        )

        # -------------------------------------------------
        # CONNECT OPPORTUNITY INTELLIGENCE TO COMMERCE
        # -------------------------------------------------

        self.commerce_opportunity.opportunity_intelligence = (
            self.opportunity_intelligence
        )

        print(
            "✓ Opportunity Intelligence connected to Commerce"
        )

        # -------------------------------------------------
        # CONNECT CUSTOMER INTELLIGENCE TO OPPORTUNITIES
        # -------------------------------------------------

        self.opportunity_intelligence.customer_intelligence = (
            self.customer_intelligence
        )

        print(
            "✓ Customer Intelligence connected to Opportunity Intelligence"
        )

        # -------------------------------------------------
        # CUSTOMER WORK INTAKE
        # -------------------------------------------------

        self.customer_work_intake = CustomerWorkIntake(
            customer_intelligence=self.customer_intelligence,
            opportunity_intelligence=self.opportunity_intelligence,
            notifications=self.notifications,
            approval_service=self.approval_service,
            requirement_investigator=self.work_requirement_investigator,
            audit_log=self.audit_log,
        )

        self.registry.register(
            "customer_work_intake",
            self.customer_work_intake
        )

        print(
            "✓ Customer Work Intake connected"
        )

        # -------------------------------------------------
        # CONNECT PROJECT REGISTRY TO CUSTOMER INTELLIGENCE
        # -------------------------------------------------

        self.project_registry.customer_intelligence = (
            self.customer_intelligence
        )

        print(
            "✓ Project Registry connected to Customer Intelligence"
        )

        # -------------------------------------------------
        # CONNECT PROJECT REGISTRY TO OPPORTUNITY INTELLIGENCE
        # -------------------------------------------------

        self.opportunity_intelligence.project_registry = (
            self.project_registry
        )

        print(
            "✓ Project Registry connected to Opportunity Intelligence"
        )

        # -------------------------------------------------
        # LEAD GENERATION
        # -------------------------------------------------

        self.lead_generation = LeadGenerationEngine(
            customer_intelligence=self.customer_intelligence,
            opportunity_intelligence=self.opportunity_intelligence,
            audit_log=self.audit_log,
        )

        self.registry.register(
            "lead_generation",
            self.lead_generation
        )

        print(
            "✓ Lead Generation connected to Customer and Opportunity Intelligence"
        )

        # -------------------------------------------------
        # OWNER REPORT
        # -------------------------------------------------

        self.owner_report = OwnerReport(
            revenue_tracker=self.revenue_tracker,
            opportunity_intelligence=self.opportunity_intelligence,
            payment_profile=self.payment_profile,
            notifications=self.notifications,
            event_history=self.event_history,
        )

        self.registry.register(
            "owner_report",
            self.owner_report
        )


        # -------------------------------------------------
        # PROJECT UNDERSTANDING ENGINE
        # -------------------------------------------------

        self.project_understanding = ProjectUnderstandingEngine()

        self.registry.register(
            "project_understanding",
            self.project_understanding
        )

        # -------------------------------------------------
        # REPOSITORY INTELLIGENCE
        # -------------------------------------------------

        self.repository_intelligence = RepositoryIntelligence()

        self.registry.register(
            "repository_intelligence",
            self.repository_intelligence
        )

        # Public service discovery and bounded, read-only remote repository analysis.
        self.client_discovery_service = ClientDiscoveryService(
            work_service_registry=self.work_service_registry,
            capability_registry=self.capability_registry,
        )
        self.registry.register(
            "client_discovery_service", self.client_discovery_service
        )

        self.github_repository_reader = GitHubRepositoryReader()
        self.registry.register(
            "github_repository_reader", self.github_repository_reader
        )

        self.remote_repository_analyzer = RemoteRepositoryAnalyzer(
            repository_reader=self.github_repository_reader,
            repository_intelligence=self.repository_intelligence,
        )
        self.registry.register(
            "remote_repository_analyzer", self.remote_repository_analyzer
        )

        # -------------------------------------------------
        # EVOLUTION ARCHITECT
        # -------------------------------------------------

        self.evolution_architect = EvolutionArchitect(
            project_path=".",
            repository_intelligence=self.repository_intelligence,
        )
        self.registry.register(
            "evolution_architect",
            self.evolution_architect,
        )

        # -------------------------------------------------
        # EVOLUTION BUILD COORDINATOR
        # -------------------------------------------------
        # Prefer XYFUSS's own locally fine-tuned checkpoint when configured.
        # The external compatible provider remains a replaceable bootstrap fallback.
        self.coding_proposal_provider = (
            LocalXyfussCodingModelProvider.from_environment()
        )
        if self.coding_proposal_provider is None:
            self.coding_proposal_provider = (
                OpenAICompatibleCodingProposalProvider.from_environment()
            )
        if self.coding_proposal_provider is not None:
            self.registry.register(
                "coding_proposal_provider",
                self.coding_proposal_provider,
            )

        self.evolution_build_coordinator = EvolutionBuildCoordinator(
            evolution_architect=self.evolution_architect,
            coding_work_executor=self.coding_work_executor,
            approval_service=self.approval_service,
            audit_log=self.audit_log,
            proposal_provider=self.coding_proposal_provider,
            service_registry=self.registry,
        )
        self.registry.register(
            "evolution_build_coordinator",
            self.evolution_build_coordinator,
        )

        # -------------------------------------------------
        # EVIDENCE ENGINE
        # -------------------------------------------------

        self.evidence_engine = EvidenceEngine()

        self.registry.register(
            "evidence_engine",
            self.evidence_engine
        )

        # -------------------------------------------------
        # OPPORTUNITY LEGITIMACY ASSESSOR
        # -------------------------------------------------
        self.opportunity_legitimacy_assessor = (
            OpportunityLegitimacyAssessor()
        )
        self.registry.register(
            "opportunity_legitimacy_assessor",
            self.opportunity_legitimacy_assessor
        )

        # -------------------------------------------------
        # WORK EXECUTION COORDINATOR
        # -------------------------------------------------

        self.work_execution_coordinator = WorkExecutionCoordinator(
            work_service_registry=self.work_service_registry,
            service_registry=self.registry,
            evidence_engine=self.evidence_engine,
            approval_service=self.approval_service,
            runtime_authorization=self.runtime_authorization,
        )

        self.registry.register(
            "work_execution_coordinator",
            self.work_execution_coordinator
        )

        # -------------------------------------------------
        # WORK DELIVERY VERIFIER
        # -------------------------------------------------
        self.work_delivery_verifier = WorkDeliveryVerifier(
            work_service_registry=self.work_service_registry,
            evidence_engine=self.evidence_engine,
            opportunity_intelligence=self.opportunity_intelligence,
        )
        self.registry.register(
            "work_delivery_verifier",
            self.work_delivery_verifier
        )

        # Customer delivery remains disabled until explicit consent and SMTP/output policy are configured.
        self.client_delivery_service = ClientDeliveryService()
        self.registry.register(
            "client_delivery_service",
            self.client_delivery_service
        )

        # -------------------------------------------------
        # CLIENT REQUIREMENT VERIFIER
        # -------------------------------------------------
        self.client_requirement_verifier = ClientRequirementVerifier()
        self.registry.register(
            "client_requirement_verifier",
            self.client_requirement_verifier
        )

        # -------------------------------------------------
        # WORK LIFECYCLE COORDINATOR
        # -------------------------------------------------
        self.work_lifecycle_coordinator = WorkLifecycleCoordinator(
            opportunity_intelligence=self.opportunity_intelligence,
            approval_service=self.approval_service,
            work_execution_coordinator=self.work_execution_coordinator,
            work_delivery_verifier=self.work_delivery_verifier,
            client_requirement_verifier=self.client_requirement_verifier,
            work_service_registry=self.work_service_registry,
            work_execution_policy=self.work_execution_policy,
            runtime_authorization=self.runtime_authorization,
            memory=self.memory,
            client_delivery_service=self.client_delivery_service,
        )
        self.registry.register(
            "work_lifecycle_coordinator",
            self.work_lifecycle_coordinator
        )

        # -------------------------------------------------
        # CONNECT EVIDENCE ENGINE TO INTELLIGENCE ORCHESTRATOR
        # -------------------------------------------------

        self.intelligence_orchestrator.evidence_engine = (
            self.evidence_engine
        )

        # -------------------------------------------------
        # GLOBAL LEARNING SYSTEM
        # -------------------------------------------------

        self.global_source_discovery = GlobalSourceDiscovery()

        self.registry.register(
            "global_source_discovery",
            self.global_source_discovery
        )

        self.global_source_network = GlobalSourceNetwork()
        self.global_source_network.register_default_network()

        self.registry.register(
            "global_source_network",
            self.global_source_network
        )

        self.global_source_adapter = GlobalSourceAdapter()

        self.registry.register(
            "global_source_adapter",
            self.global_source_adapter
        )

        self.global_collector = GlobalCollector()

        self.registry.register(
            "global_collector",
            self.global_collector
        )

        # -------------------------------------------------
        # WEB DATA EXTRACTION EXECUTOR
        # -------------------------------------------------
        self.web_data_extraction_executor = WebDataExtractionExecutor(
            collector=self.global_collector,
            data_job_orchestrator=self.data_job_orchestrator,
            runtime_path_policy=self.runtime_path_policy,
            evidence_engine=self.evidence_engine,
            audit_log=self.audit_log,
        )

        self.registry.register(
            "web_data_extraction_executor",
            self.web_data_extraction_executor
        )

        # -------------------------------------------------
        # CONNECT WORK HUNTER TO EXISTING WORK SERVICES
        # -------------------------------------------------

        self.work_hunter.opportunity_intelligence = (
            self.opportunity_intelligence
        )
        self.work_hunter.collector = self.global_collector
        self.work_hunter.evidence_engine = self.evidence_engine
        self.work_hunter.legitimacy_assessor = (
            self.opportunity_legitimacy_assessor
        )

        # -------------------------------------------------
        # WORK OPPORTUNITY DISCOVERY
        # -------------------------------------------------

        self.work_opportunity_discovery = WorkOpportunityDiscovery(
            collector=self.global_collector,
            work_hunter=self.work_hunter,
            evidence_engine=self.evidence_engine,
            requirement_investigator=self.work_requirement_investigator,
        )

        self.registry.register(
            "work_opportunity_discovery",
            self.work_opportunity_discovery
        )

        self.work_opportunity_url_discovery = WorkOpportunityURLDiscovery()

        self.registry.register(
            "work_opportunity_url_discovery",
            self.work_opportunity_url_discovery
        )

        # -------------------------------------------------
        # SEARXNG SEARCH PROVIDER
        # -------------------------------------------------

        self.searxng_search_provider = SearXNGSearchProvider(
            self.configuration
        )

        self.registry.register(
            "searxng_search_provider",
            self.searxng_search_provider
        )

        self.freelancer_search_provider = FreelancerSearchProvider(
            self.configuration
        )
        self.arbeitnow_search_provider = ArbeitnowSearchProvider()
        self.himalayas_search_provider = HimalayasSearchProvider(
            self.configuration
        )

        self.registry.register(
            "freelancer_search_provider",
            self.freelancer_search_provider
        )
        self.registry.register(
            "arbeitnow_search_provider",
            self.arbeitnow_search_provider
        )
        self.registry.register(
            "himalayas_search_provider",
            self.himalayas_search_provider
        )

        self.work_opportunity_discovery_coordinator = (
            WorkOpportunityDiscoveryCoordinator(
                search_provider=self.searxng_search_provider,
                search_providers={
                    "searxng": self.searxng_search_provider,
                    "freelancer": self.freelancer_search_provider,
                    "arbeitnow": self.arbeitnow_search_provider,
                    "himalayas": self.himalayas_search_provider,
                },
                url_discovery=self.work_opportunity_url_discovery,
                work_discovery=self.work_opportunity_discovery,
            )
        )

        self.registry.register(
            "work_opportunity_discovery_coordinator",
            self.work_opportunity_discovery_coordinator
        )

        # -------------------------------------------------
        # PROJECT PROMOTION INTELLIGENCE (READ-ONLY)
        # -------------------------------------------------
        self.project_promotion_intelligence = ProjectPromotionIntelligence({
            "name": "Xyfuss God Mode",
            "description": (
                "Python engineering intelligence, workflow automation, "
                "software development, data quality and evidence-based tools."
            ),
            "keywords": [
                "Python", "automation", "data quality",
                "software development", "engineering intelligence",
            ],
            "capabilities": [
                "workflow automation", "developer tools",
                "software engineering", "data validation",
            ],
            "target_audience": [
                "developers", "engineering teams",
                "open source maintainers", "software teams",
            ],
        })
        self.registry.register(
            "project_promotion_intelligence",
            self.project_promotion_intelligence,
        )

        # -------------------------------------------------
        # AUTONOMOUS WORK ORCHESTRATOR
        # -------------------------------------------------
        self.autonomous_work_orchestrator = AutonomousWorkOrchestrator()

        self.autonomous_work_mission_runner = (
            AutonomousWorkMissionRunner(
                orchestrator=self.autonomous_work_orchestrator,
                opportunity_intelligence=self.opportunity_intelligence,
                approval_service=self.approval_service,
                work_lifecycle_coordinator=(
                    self.work_lifecycle_coordinator
                ),
            )
        )

        self.registry.register(
            "autonomous_work_mission_runner",
            self.autonomous_work_mission_runner
        )

        # -------------------------------------------------
        # CONTINUOUS RUNTIME CONTROLLER
        # -------------------------------------------------
        self.runtime_controller = RuntimeController(
            configuration=self.configuration,
            maintenance_monitor=self.maintenance,
            recovery_manager=self.recovery,
            work_opportunity_discovery_coordinator=(
                self.work_opportunity_discovery_coordinator
            ),
            work_hunter=self.work_hunter,
            approval_service=self.approval_service,
            autonomous_work_orchestrator=self.autonomous_work_orchestrator,
        autonomous_work_mission_runner=self.autonomous_work_mission_runner,
            work_discovery_policy=self.work_discovery_policy,
        )

        self.registry.register(
            "autonomous_work_orchestrator",
            self.autonomous_work_orchestrator
        )

        self.registry.register(
            "runtime_controller",
            self.runtime_controller
        )

        self.global_discovery_coordinator = GlobalDiscoveryCoordinator(
            discovery=self.global_source_discovery,
            source_network=self.global_source_network,
            adapter=self.global_source_adapter,
        )

        self.registry.register(
            "global_discovery_coordinator",
            self.global_discovery_coordinator
        )

        self.global_discovery_processor = GlobalDiscoveryProcessor()

        self.registry.register(
            "global_discovery_processor",
            self.global_discovery_processor
        )

        self.global_knowledge_extractor = GlobalKnowledgeExtractor()

        self.registry.register(
            "global_knowledge_extractor",
            self.global_knowledge_extractor
        )

        self.global_evidence_evaluator = EvidenceEvaluator()

        self.registry.register(
            "global_evidence_evaluator",
            self.global_evidence_evaluator
        )

        # -------------------------------------------------
        # OPPORTUNITY-TO-DELIVERY INTELLIGENCE (ODI)
        # -------------------------------------------------
        # ODI coordinates existing challenge/evidence services; it does not
        # create a parallel opportunity registry or execution engine.
        self.opportunity_delivery_intelligence = OpportunityDeliveryIntelligence(
            challenge_registry=self.challenge_registry,
            evidence_engine=self.evidence_engine,
            evidence_evaluator=self.global_evidence_evaluator,
            audit_log=self.audit_log,
            event_bus=self.event_bus,
        )
        self.registry.register(
            "opportunity_delivery_intelligence",
            self.opportunity_delivery_intelligence,
        )

        self.global_knowledge_engine = GlobalKnowledgeEngine()

        self.registry.register(
            "global_knowledge_engine",
            self.global_knowledge_engine
        )

        self.global_learning_pipeline = GlobalLearningPipeline(
            discovery=self.global_source_discovery,
            adapter=self.global_source_adapter,
            collector=self.global_collector,
            extractor=self.global_knowledge_extractor,
            evidence_evaluator=self.global_evidence_evaluator,
            knowledge_engine=self.global_knowledge_engine,
            memory=self.memory,
            processor=self.global_discovery_processor,
            coordinator=self.global_discovery_coordinator,
        )

        self.registry.register(
            "global_learning_pipeline",
            self.global_learning_pipeline
        )

        print(
            "✓ Global Learning System connected"
        )

        # -------------------------------------------------
        # CAPABILITIES
        # -------------------------------------------------

        self.register_builtin_capabilities()
        self.register_builtin_work_services()

        # -------------------------------------------------
        # MAINTENANCE TARGETS
        # -------------------------------------------------

        self.register_builtin_maintenance_targets()

        # -------------------------------------------------
        # EVENTS
        # -------------------------------------------------

        self.event_bus.subscribe_all(
            self._handle_event
        )

        # -------------------------------------------------
        # COMMANDS
        # -------------------------------------------------

        self.command_center.register(
            "cloud status",
            self.show_private_cloud_status,
            "Show Xyfuss local private-cloud status",
        )

        self.command_center.register(
            "cloud nodes",
            self.show_private_cloud_nodes,
            "List registered Xyfuss private-cloud compute nodes",
        )

        self.command_center.register(
            "cloud node register local",
            self.register_private_cloud_local_node,
            "Register or refresh this machine as a local Xyfuss compute node",
        )

        self.command_center.register(
            "cloud inspect",
            self.inspect_private_cloud_host,
            "Inspect local compute, memory, storage, and network configuration",
        )

        self.command_center.register(
            "analyze",
            self.analyze,
            "Analyze Xyfuss system health"
        )

        self.command_center.register(
            "kernel status",
            self.status,
            "Show kernel and service status",
            requires_authentication=True
        )

        self.command_center.register(
            "scheduler",
            self.show_scheduler,
            "Show registered Xyfuss scheduled jobs"
        )

        self.command_center.register(
            "scheduler jobs",
            self.show_scheduler,
            "List registered Xyfuss scheduled jobs"
        )

        self.command_center.register(
            "scheduler run all",
            self.run_scheduler_all,
            "Run all registered Xyfuss scheduled jobs"
        )

        self.command_center.register(
            "services",
            self.services,
            "List registered Xyfuss services"
        )

        self.command_center.register(
            "capabilities",
            self.show_capabilities,
            "Show available Xyfuss capabilities"
        )

        self.command_center.register(
            "configuration",
            self.show_configuration,
            "Show current Xyfuss configuration"
        )

        self.command_center.register(
            "configuration status",
            self.show_configuration_status,
            "Show Xyfuss configuration status"
        )

        self.command_center.register(
            "authentication status",
            self.show_authentication_status,
            "Show Xyfuss authentication status"
        )

        self.command_center.register(
            "authentication setup",
            self.setup_authentication,
            "Create the initial Xyfuss authentication identity"
        )

        self.command_center.register(
            "authentication login",
            self.login_authentication,
            "Authenticate the Xyfuss operator"
        )

        self.command_center.register(
            "authentication logout",
            self.logout_authentication,
            "End the current Xyfuss authentication session"
        )

        self.command_center.register(
            "authentication recover",
            self.recover_authentication,
            "Recover the local Xyfuss authentication credential",
        )


        self.command_center.register(
            "copilot business status",
            self.copilot_business_status,
            "Show business intelligence through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot business list_customers",
            self.copilot_business_list_customers,
            "List customers through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot business list_leads",
            self.copilot_business_list_leads,
            "List business leads through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot business list_opportunities",
            self.copilot_business_list_opportunities,
            "List business opportunities through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot business find_opportunities",
            self.copilot_business_find_opportunities,
            "Find business opportunities through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot business deadline_opportunities",
            self.copilot_business_deadline_opportunities,
            "Show deadline-related opportunities through the Copilot bridge",
            requires_authentication=True
        )


        self.command_center.register(
            "copilot project_management status",
            self.copilot_project_management_status,
            "Show project-management status through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot project_management view_tasks",
            self.copilot_project_management_view_tasks,
            "View tasks through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot project_management suggestions",
            self.copilot_project_management_suggestions,
            "Suggest next tasks through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot project_management add_task",
            self.copilot_project_management_add_task,
            "Add a task through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot project_management update_progress",
            self.copilot_project_management_update_progress,
            "Update task progress through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot data_intelligence status",
            self.copilot_data_intelligence_status,
            "Show data intelligence job status through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "copilot data_intelligence run",
            self.copilot_data_intelligence_run,
            "Run an authorized data-quality job through the Copilot bridge",
            requires_authentication=True
        )

        self.command_center.register(
            "memory",
            self.show_memory,
            "Show Xyfuss memory"
        )

        self.command_center.register(
            "memory status",
            self.show_memory_status,
            "Show Xyfuss memory status"
        )

        self.command_center.register(
            "tasks",
            self.show_tasks,
            "Show Xyfuss tasks"
        )

        self.command_center.register(
            "task status",
            self.show_task_status,
            "Show Xyfuss task status"
        )

        self.command_center.register(
            "task suggestions",
            self.show_task_suggestions,
            "Suggest the next Xyfuss tasks"
        )

        self.command_center.register(
            "update task progress",
            self.update_task_progress,
            "Update task progress"
        )

        # -------------------------------------------------
        # COMMERCE COMMANDS
        # -------------------------------------------------

        self.command_center.register(
            "commerce status",
            self.show_commerce_status,
            "Show Xyfuss commerce opportunity status"
        )

        self.command_center.register(
            "commerce opportunities",
            self.show_commerce_opportunities,
            "Show Xyfuss commerce opportunities"
        )

        # -------------------------------------------------
        # CUSTOMER INTELLIGENCE COMMANDS
        # -------------------------------------------------

        self.command_center.register(
            "customers",
            self.show_customers,
            "Show registered Xyfuss customers"
        )

        self.command_center.register(
            "customer status",
            self.show_customer_status,
            "Show Xyfuss customer intelligence status"
        )


        self.command_center.register(
            "memory search",
            self.search_memory,
            "Search Xyfuss memory"
        )



        self.command_center.register(
            "stability",
            self.show_stability,
            "Show Xyfuss stability status"
        )

        self.command_center.register(
            "diagnose",
            self.diagnose_failure,
            "Diagnose a reported Xyfuss failure"
        )

        self.command_center.register(
            "failure history",
            self.show_failure_history,
            "Show recent Xyfuss failures"
        )

        self.command_center.register(
            "recovery status",
            self.show_recovery,
            "Show current Xyfuss recovery point"
        )

        self.command_center.register(
            "create recovery point",
            self.create_recovery_point,
            "Create a verified Xyfuss recovery point"
        )

        self.command_center.register(
            "maintenance",
            self.show_maintenance,
            "Run Xyfuss maintenance inspection"
        )

        self.command_center.register(
            "maintenance targets",
            self.show_maintenance_targets,
            "Show registered maintenance targets"
        )

        self.command_center.register(
            "profile data",
            self.profile_data_command,
            "Profile a CSV or JSON dataset"
        )

        self.command_center.register(
            "clean data",
            self.clean_data_command,
            "Clean a CSV or JSON dataset safely"
        )

        self.command_center.register(
            "validate data",
            self.validate_data_command,
            "Validate a CSV or JSON dataset"
        )

        self.command_center.register(
            "reconcile data",
            self.reconcile_data_command,
            "Compare two CSV or JSON datasets"
        )

        self.command_center.register(
            "analyze anomalies",
            self.analyze_anomalies_command,
            "Detect unusual patterns in a CSV or JSON dataset"
        )

        self.command_center.register(
            "run data job",
            self.run_data_job_command,
            "Run a complete CSV or JSON data-quality job"
        )

        self.command_center.register(
            "data job status",
            self.show_data_job_status,
            "Show the latest Xyfuss data-quality job status"
        )



        self.command_center.register(
            "understand project",
            self.understand_project_command,
            "Analyze and understand a software project"
        )

        self.command_center.register(
            "analyze repository",
            self.analyze_repository_command,
            "Analyze repository dependencies, architecture, entry points, and connectivity"
        )

        self.command_center.register(
            "evolution status",
            self.show_evolution_status,
            "Show XYFUSS Evolution Architect status"
        )

        self.command_center.register(
            "evolution assess",
            self.run_evolution_assessment,
            "Inspect XYFUSS and report evidence-based development recommendations"
        )

        self.command_center.register(
            "evolution build plan",
            self.prepare_evolution_build_plan,
            "Prepare a bounded build plan for a selected evolution recommendation"
        )

        self.command_center.register(
            "evolution build status",
            self.show_evolution_build_status,
            "Show approval-gated evolution build status"
        )

        self.command_center.register(
            "evolution build propose",
            self.prepare_evolution_build_proposal,
            "Request a code proposal from the configured coding provider"
        )

        self.command_center.register(
            "evolution build decide",
            self.decide_evolution_build,
            "Approve or decline one pending Evolution code proposal"
        )

        self.command_center.register(
            "evolution build execute",
            self.execute_evolution_build,
            "Execute one approved Evolution code proposal"
        )

        self.command_center.register(
            "events",
            self.show_events,
            "Show Xyfuss event history"
        )

        self.command_center.register(
            "audit history",
            self.show_audit,
            "Show Xyfuss audit history"
        )

        self.command_center.register(
            "notifications",
            self.show_notifications,
            "Show Xyfuss notifications"
        )

        self.command_center.register(
            "list features",
            self.list_features,
            "List installed feature plugins"
        )

        self.command_center.register(
            "add feature",
            self.add_feature_command,
            "Create and activate a new feature"
        )

        self.command_center.register(
            "feature status",
            self.feature_status_command,
            "Show a feature's status"
        )

        self.command_center.register(
            "impact",
            self.show_impact,
            "Show Xyfuss impact summary"
        )

        self.command_center.register(
            "impact records",
            self.show_impact_records,
            "List recorded impact results"
        )

        self.command_center.register(
            "revenue",
            self.show_revenue,
            "Show verified revenue summary"
        )

        self.command_center.register(
            "revenue transactions",
            self.show_revenue_transactions,
            "List verified revenue transactions"
        )

        self.command_center.register(
            "verified learning",
            self.show_verified_learning,
            "Review previously recorded, verified successful learning",
        )

        self.command_center.register(
            "opportunities",
            self.show_opportunities,
            "Show discovered Xyfuss opportunities"
        )

        self.command_center.register(
            "work discover",
            self.discover_live_work_leads,
            "Search the live web for potential paid-work leads",
            requires_authentication=True,
        )

        self.command_center.register(
            "gallery discover",
            self.discover_gallery_images,
            "Discover images in shared storage without modifying them",
            requires_authentication=True,
        )

        self.command_center.register(
            "gallery select",
            self.select_gallery_images,
            "Select discovered gallery images for LifeStory",
            requires_authentication=True,
        )

        self.command_center.register(
            "gallery import",
            self.import_gallery_photos,
            "Import confirmed Gallery selections into LifeStory",
            requires_authentication=True,
        )

        self.command_center.register(
            "work candidates",
            self.show_work_candidates,
            "Show saved work candidates and their current review status",
            requires_authentication=True,
        )

        self.command_center.register(
            "work legitimacy",
            self.show_work_legitimacy,
            "Review saved work opportunity legitimacy assessments",
            requires_authentication=True,
        )

        self.command_center.register(
            "work requirements",
            self.show_work_requirements,
            "Review saved work requirement investigations",
            requires_authentication=True,
        )

        self.command_center.register(
            "work match",
            self.show_work_capability_matches,
            "Review saved work candidates against registered Xyfuss services",
            requires_authentication=True,
        )

        self.command_center.register(
            "work qualified",
            self.show_qualified_work_opportunities,
            "Review saved qualified work opportunities without changing state",
            requires_authentication=True,
        )

        self.command_center.register(
            "work mission prepare",
            self.prepare_work_mission_interactively,
            "Prepare an existing eligible mission; does not approve or execute it",
            requires_authentication=True,
        )

        self.command_center.register(
            "work mission execute",
            self.execute_work_mission_interactively,
            "Request execution approval or execute an approved work mission",
            requires_authentication=True,
        )

        self.command_center.register(
            "work approvals",
            self.show_pending_approvals,
            "Review active pending human approval requests",
            requires_authentication=True,
        )
        self.command_center.register(
            "work results",
            self.show_work_results,
            "Review saved work execution evidence without executing or changing state",
            requires_authentication=True,
        )

        self.command_center.register(
            "work delivery status",
            self.show_work_delivery_status,
            "Review recorded delivery verification without executing work or changing state",
            requires_authentication=True,
        )
        self.command_center.register(
            "work candidate renew",
            self.renew_work_candidate_approval,
            "Manually renew one expired candidate promotion approval",
            requires_authentication=True,
        )

        self.command_center.register(
            "opportunity status",
            self.show_opportunity_status,
            "Show Xyfuss opportunity status"
        )

        self.command_center.register(
            "owner report",
            self.show_owner_report,
            "Show Xyfuss owner revenue and opportunity report"
        )

        self.command_center.register(
            "specialists",
            self.show_specialists,
            "List all fifteen domain specialists and the cross-domain information agent, with implementation status",
        )

        self.command_center.register(
            "consult all specialists",
            self.consult_all_specialists,
            "Submit one client request to Central Intelligence for a full specialist consultation",
        )

        self.command_center.register(
            "talk",
            self.talk_to_xyfuss,
            "Talk naturally with XYFUSS through the kernel and specialist agents",
        )

        # -------------------------------------------------
        # SPECIALIST AGENTS / CENTRAL INTELLIGENCE DISPATCH
        # -------------------------------------------------

        # Activate fifteen domain specialists plus the cross-domain information agent. Public-search agents
        # share the configured provider but retain independent domain prompts.
        self.agent_registry = build_default_agent_registry()
        self.agent_coordinator = AgentCoordinator(
            self.agent_registry,
            trusted_sender_ids=("central_intelligence",),
        )
        self.talent_agent = TalentAgent()
        self.education_agent = EducationAgent()
        self.research_evidence_agent = ResearchEvidenceAgent(
            search_providers={
                "arbeitnow": self.arbeitnow_search_provider,
                "himalayas": self.himalayas_search_provider,
                "freelancer": self.freelancer_search_provider,
                "searxng": self.searxng_search_provider,
            },
            collector=self.global_collector,
            evidence_engine=self.evidence_engine,
            url_discovery=self.work_opportunity_url_discovery,
        )
        self.world_information_agent = WorldInformationAgent(
            search_provider=self.searxng_search_provider,
            collector=self.global_collector,
        )
        self.specialist_agents = {
            "cash": CashAgent(self.searxng_search_provider),
            "health": HealthAgent(self.searxng_search_provider),
            "politics_civic": PoliticsCivicAgent(self.searxng_search_provider),
            "guidance": GuidanceAgent(),
            "safety": SafetyAgent(self.searxng_search_provider),
            "coding_engineering": CodingEngineeringAgent(
                repository_intelligence=self.repository_intelligence,
                remote_repository_analyzer=self.remote_repository_analyzer,
            ),
            "execution_delivery": ExecutionDeliveryAgent(),
            "payment_revenue": PaymentRevenueAgent(),
            "memory_learning": MemoryLearningAgent(),
            "opportunity_verification": OpportunityVerificationAgent(self.searxng_search_provider),
            "marketing": MarketingAgent(),
            "customer_support": CustomerSupportAgent(),
        }
        active_agents = {
            "talent": self.talent_agent,
            "education": self.education_agent,
            "research_evidence": self.research_evidence_agent,
            "world_information": self.world_information_agent,
            **self.specialist_agents,
        }
        for agent_id, agent in active_agents.items():
            self.agent_coordinator.register_handler(agent_id, agent.handle)
            self.registry.register(agent_id + "_agent", agent)

        self.registry.register("agent_registry", self.agent_registry)
        self.registry.register("agent_coordinator", self.agent_coordinator)

        agent_definitions = list_default_agent_definitions()
        self.central_intelligence = CentralIntelligence(
            self.agent_coordinator,
            agent_definitions,
            event_bus=self.event_bus,
            audit_log=self.audit_log,
        )
        self.registry.register("central_intelligence", self.central_intelligence)

        # One central intelligence, with strict separation between public
        # client assistance and authenticated private owner development.
        self.central_agent_mode = CentralAgentModeController(
            central_intelligence=self.central_intelligence,
            audit_log=self.audit_log,
        )
        self.registry.register("central_agent_mode", self.central_agent_mode)

        # Proposals are prepared without source writes and only applied after
        # explicit owner approval bound to the current repository and file hashes.
        self.change_proposal_manager = ChangeProposalManager(
            repository_root=Path(__file__).resolve().parents[1],
            audit_log=self.audit_log,
        )
        self.registry.register("change_proposal_manager", self.change_proposal_manager)

        # Explainable intent planner selects relevant registered specialists.
        self.conversation_intent_planner = ConversationIntentPlanner(agent_definitions)
        self.registry.register("conversation_intent_planner", self.conversation_intent_planner)

        # Read-only request router connects natural-language intent to existing services.
        self.kernel_service_router = KernelServiceRouter(self.registry)
        self.registry.register("kernel_service_router", self.kernel_service_router)

        # One human-facing conversation entry point into the existing kernel.
        self.conversation_gateway = KernelConversationGateway(
            central_intelligence=self.central_intelligence,
            service_registry=self.registry,
            event_bus=self.event_bus,
            capability_registry=self.capability_registry,
            service_router=self.kernel_service_router,
            intent_planner=self.conversation_intent_planner,
        )
        self.registry.register("conversation_gateway", self.conversation_gateway)

        self.system_integration_report = SystemIntegrationReport(self)
        self.registry.register("system_integration_report", self.system_integration_report)

        print(
            "\nAll core services started successfully."
        )

    def delegate_agent_task(
        self,
        recipient_agent,
        task_id,
        purpose,
        payload,
        requested_action,
        consent_scope,
        evidence=None,
        limitations=None,
        sensitivity="personal",
    ):
        """Delegate one bounded task to an activated specialist handler.

        Central Intelligence is the fixed sender. Only registered specialists
        with an attached handler can receive tasks. This is in-process routing,
        not an autonomous planner or an authentication/permission boundary.
        """
        message = {
            "schema_version": "1.0",
            "message_id": "ci-" + uuid4().hex,
            "task_id": task_id,
            "sender_agent": "central_intelligence",
            "recipient_agent": recipient_agent,
            "message_type": "task.request",
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "purpose": purpose,
            "payload": payload,
            "evidence": [] if evidence is None else evidence,
            "limitations": [] if limitations is None else limitations,
            "requested_action": requested_action,
            "sensitivity": sensitivity,
            "consent_scope": consent_scope,
        }
        return self.agent_coordinator.dispatch(message)

    def show_private_cloud_status(self):
        """Display the local-only Xyfuss private-cloud status."""
        print("\n===== XYFUSS PRIVATE CLOUD STATUS =====")
        print(json.dumps(self.private_cloud.status(), indent=2))

    def inspect_private_cloud_host(self):
        """Display read-only host inventory; no external calls are made."""
        print("\n===== XYFUSS PRIVATE CLOUD HOST INVENTORY =====")
        print(json.dumps(self.private_cloud.inspect_host(), indent=2))

    # -------------------------------------------------
    # BUILT-IN SCHEDULER JOBS
    # -------------------------------------------------

    def show_private_cloud_nodes(self):
        """List locally observed private-cloud nodes."""
        print("\n===== XYFUSS PRIVATE CLOUD NODES =====")
        print(json.dumps(self.private_cloud_nodes.status(), indent=2))

    def register_private_cloud_local_node(self):
        """Refresh this machine in the local private-cloud node registry."""
        node = self.private_cloud_nodes.register_local_node()
        print(json.dumps(node, indent=2))

    def register_builtin_scheduler_jobs(self):
        """Register safe, read-only internal scheduler jobs."""

        self.scheduler.add_job(
            "system_health_check",
            self.show_stability,
            "Run the existing Xyfuss stability status check."
        )

        self.scheduler.add_job(
            "opportunity_review",
            self.show_opportunities,
            "Review currently discovered opportunities without accepting them."
        )

        self.scheduler.add_job(
            "revenue_review",
            self.show_revenue,
            "Review verified revenue without creating or modifying transactions."
        )

    # -------------------------------------------------
    # BUILT-IN CAPABILITIES
    # -------------------------------------------------

    def register_builtin_capabilities(self):

        capabilities = [
            {
                "name": "authentication",
                "category": "security",
                "description": (
                    "Authenticate the Xyfuss operator and manage secure sessions."
                ),
                "services": [
                    "authentication"
                ],
                "capabilities": [
                    "setup",
                    "login",
                    "logout",
                    "session",
                    "authentication_status"
                ]
            },
            {
                "name": "project_management",
                "category": "productivity",
                "description": (
                    "Track projects, tasks, priorities, progress, "
                    "history, and next-step suggestions."
                ),
                "services": [
                    "project_tracker",
                    "task_manager"
                ],
                "capabilities": [
                    "projects",
                    "tasks",
                    "tracking",
                    "progress",
                    "task_priority",
                    "task_history",
                    "task_suggestions"
                ]
            },
            {
                "name": "backup_recovery",
                "category": "reliability",
                "description": (
                    "Create and verify project restore points."
                ),
                "services": [
                    "backup_manager",
                    "recovery_manager"
                ],
                "capabilities": [
                    "backup",
                    "snapshot",
                    "restore",
                    "recovery"
                ]
            },
            {
                "name": "security_integrity",
                "category": "security",
                "description": (
                    "Protect files and verify integrity."
                ),
                "services": [
                    "guardian",
                    "integrity_checker"
                ],
                "capabilities": [
                    "protect",
                    "integrity",
                    "audit",
                    "security"
                ]
            },
            {
                "name": "feature_automation",
                "category": "development",
                "description": (
                    "Create and activate validated features."
                ),
                "services": [
                    "feature_manager",
                    "feature_validator"
                ],
                "capabilities": [
                    "create",
                    "validate",
                    "activate",
                    "plugins"
                ]
            },
            {
                "name": "coding",
                "category": "development",
                "description": (
                    "Perform controlled debugging, bug fixing, software development, "
                    "repository analysis, and testing."
                ),
                "services": [
                    "coding_work"
                ],
                "capabilities": [
                    "debugging",
                    "bug_fixing",
                    "software_development",
                    "repository_analysis",
                    "testing"
                ]
            },
            {
                "name": "event_intelligence",
                "category": "intelligence",
                "description": (
                    "Track events and system activity."
                ),
                "services": [
                    "event_bus",
                    "event_history",
                    "intelligence_engine"
                ],
                "capabilities": [
                    "events",
                    "analysis",
                    "monitoring",
                    "health"
                ]
            },
            {
                "name": "problem_investigation",
                "category": "intelligence",
                "description": (
                    "Investigate problems using the existing Xyfuss "
                    "intelligence layers without modifying project files."
                ),
                "services": [
                    "intelligence_orchestrator"
                ],
                "capabilities": [
                    "investigate",
                    "problem_analysis",
                    "repository_analysis",
                    "memory_recall"
                ]
            },
            {
                "name": "impact_tracking",
                "category": "business",
                "description": (
                    "Measure real outcomes and project impact."
                ),
                "services": [
                    "impact_engine"
                ],
                "capabilities": [
                    "impact",
                    "measurement",
                    "outcomes",
                    "metrics"
                ]
            },
            {
                "name": "revenue_tracking",
                "category": "finance",
                "description": (
                    "Record and verify legitimate revenue."
                ),
                "services": [
                    "revenue_tracker"
                ],
                "capabilities": [
                    "revenue",
                    "transactions",
                    "finance",
                    "verification"
                ]
            },
            {
                "name": "notifications",
                "category": "communication",
                "description": (
                    "Notify users about important events."
                ),
                "services": [
                    "notification_service"
                ],
                "capabilities": [
                    "notifications",
                    "alerts"
                ]
            },
            {
                "name": "private_cloud_nodes",
                "category": "infrastructure",
                "description": (
                    "Track locally observed self-hosted compute nodes and their "
                    "resource inventory without remote enrollment or execution."
                ),
                "services": [
                    "private_cloud_nodes"
                ],
                "capabilities": [
                    "local_node_registration",
                    "node_inventory",
                    "node_status"
                ]
            },
            {
                "name": "private_cloud",
                "category": "infrastructure",
                "description": (
                    "Inspect the local Xyfuss host and report private-cloud "
                    "resource health without provisioning remote infrastructure."
                ),
                "services": [
                    "private_cloud"
                ],
                "capabilities": [
                    "local_host_inventory",
                    "local_resource_health",
                    "self_hosted_control_plane_foundation"
                ]
            },
            {
                "name": "stability_monitoring",
                "category": "reliability",
                "description": (
                    "Detect startup and runtime stability problems."
                ),
                "services": [
                    "stability_manager"
                ],
                "capabilities": [
                    "preflight",
                    "health_checks",
                    "error_tracking",
                    "stability"
                ]
            },
            {
                "name": "failure_diagnostics",
                "category": "reliability",
                "description": (
                    "Analyze failures and provide structured "
                    "diagnostic information."
                ),
                "services": [
                    "stability_manager",
                    "failure_analyzer"
                ],
                "capabilities": [
                    "diagnose",
                    "failure_analysis",
                    "root_cause",
                    "error_tracking"
                ]
            },
            {
                "name": "recovery_management",
                "category": "reliability",
                "description": (
                    "Create and verify known-good recovery points."
                ),
                "services": [
                    "recovery_manager",
                    "backup_manager",
                    "stability_manager"
                ],
                "capabilities": [
                    "recovery",
                    "restore",
                    "known_good",
                    "snapshot_verification"
                ]
            },
            {
                "name": "maintenance_monitoring",
                "category": "reliability",
                "description": (
                    "Inspect system health and maintenance needs."
                ),
                "services": [
                    "maintenance_monitor",
                    "stability_manager",
                    "recovery_manager"
                ],
                "capabilities": [
                    "maintenance",
                    "health_review",
                    "recommendations",
                    "monitoring"
                ]
            },
            {
                "name": "general_maintenance",
                "category": "operations",
                "description": (
                    "Maintain authorized projects and systems."
                ),
                "services": [
                    "maintenance_engine"
                ],
                "capabilities": [
                    "inspect",
                    "scan",
                    "diagnose",
                    "repair",
                    "verify",
                    "report"
                ]
            },
            {
                "name": "data_intelligence",
                "category": "data",
                "description": (
                    "Profile, clean, validate, reconcile, and "
                    "detect unusual patterns in unfamiliar datasets."
                ),
                "services": [
                    "data_profiler",
                    "data_cleaner",
                    "data_validator",
                    "data_reconciler",
                    "data_anomaly_detector",
                    "evidence_engine"
                ],
                "capabilities": [
                    "profile",
                    "schema_detection",
                    "missing_values",
                    "duplicates",
                    "type_detection",
                    "statistics",
                    "clean",
                    "normalize",
                    "deduplicate",
                    "change_reporting",
                    "validate",
                    "quality_scoring",
                    "required_columns",
                    "missing_value_validation",
                    "reconcile",
                    "cross_source_comparison",
                    "evidence_analysis",
                    "discrepancy_detection",
                    "solution_recommendations",
                    "verification",
                    "anomaly_detection",
                    "outlier_detection",
                    "pattern_detection",
                    "anomaly_evidence",
                    "anomaly_investigation"
                ]
            },
            {
                "name": "customer_intelligence",
                "category": "business",
                "description": (
                    "Register, track, and maintain customer relationships, "
                    "history, linked opportunities, projects, tasks, and payments."
                ),
                "services": [
                    "customer_intelligence"
                ],
                "capabilities": [
                    "customers",
                    "registration",
                    "customer_history",
                    "customer_opportunities",
                    "customer_projects",
                    "customer_tasks",
                    "customer_payments"
                ]
            },
            {
                "name": "lead_generation",
                "category": "business",
                "description": (
                    "Capture, qualify, track, and convert legitimate business leads."
                ),
                "services": [
                    "lead_generation"
                ],
                "capabilities": [
                    "leads",
                    "capture",
                    "qualification",
                    "lead_history",
                    "conversion",
                    "lead_opportunities"
                ]
            },
            {
                "name": "work_discovery",
                "category": "business",
                "description": (
                    "Discover and investigate legitimate paid work "
                    "through the existing Xyfuss work-discovery pipeline."
                ),
                "services": [
                    "work_opportunity_discovery_coordinator"
                ],
                "capabilities": [
                    "work_discovery",
                    "discover",
                    "search",
                    "investigation"
                ]
            },
            {
                "name": "runtime_controller",
                "category": "system",
                "description": (
                    "Run one controlled Xyfuss runtime cycle using the existing "
                    "safety, discovery, approval, and autonomous work orchestration."
                ),
                "services": [
                    "runtime_controller"
                ],
                "capabilities": [
                    "run_cycle",
                    "runtime_cycle",
                    "work_discovery",
                    "autonomous_work_progress"
                ]
            },
                {
                    "name": "opportunity_intelligence",
                "category": "business",
                "description": (
                    "Register, investigate, accept, track, and manage legitimate "
                    "business opportunities and their relationships."
                ),
                "services": [
                    "opportunity_intelligence"
                ],
                "capabilities": [
                    "opportunities",
                    "registration",
                    "acceptance",
                    "opportunity_search",
                    "deadline_tracking",
                    "opportunity_status",
                    "opportunity_customers",
                    "opportunity_projects",
                    "payment_tracking"
                ]
            },
            {
                "name": "business_management",
                "category": "business",
                "description": (
                    "Unified business intelligence through the existing "
                    "customer, lead, and opportunity systems."
                ),
                "services": [
                    "customer_intelligence",
                    "lead_generation",
                    "opportunity_intelligence"
                ],
                "capabilities": [
                    "business_status",
                    "customer_status",
                    "list_customers",
                    "get_customer",
                    "list_leads",
                    "get_lead",
                    "lead_status",
                    "list_opportunities",
                    "find_opportunities",
                    "deadline_opportunities",
                    "opportunity_status"
                ]
            },
            {
                "name": "commerce_management",
                "category": "commerce",
                "description": (
                    "Manage commercial opportunities, qualification, promotion, "
                    "clicks, conversions, and commissions."
                ),
                "services": [
                    "commerce_opportunity"
                ],
                "capabilities": [
                    "commerce",
                    "discovery",
                    "qualification",
                    "promotion",
                    "affiliate",
                    "click_tracking",
                    "conversion_tracking",
                    "commission_tracking"
                ]
            },
            {
                "name": "payment_management",
                "category": "finance",
                "description": (
                    "Create orders, manage checkout, verify legitimate payments, "
                    "and support controlled payment workflows."
                ),
                "services": [
                    "payment_gateway",
                    "payment_profile"
                ],
                "capabilities": [
                    "payments",
                    "checkout",
                    "payment_verification",
                    "payment_confirmation",
                    "webhooks",
                    "payment_destination"
                ]
            },
            {
                "name": "order_management",
                "category": "commerce",
                "description": (
                    "Create, retrieve, update, and track commercial orders "
                    "and their transaction relationships."
                ),
                "services": [
                    "order_store",
                    "payment_gateway"
                ],
                "capabilities": [
                    "orders",
                    "order_creation",
                    "order_tracking",
                    "order_updates",
                    "transaction_lookup"
                ]
            },
        ]

        for item in capabilities:

            self.capability_registry.register(
                name=item["name"],
                category=item["category"],
                description=item["description"],
                services=item["services"],
                capabilities=item["capabilities"],
            metadata=item.get("metadata"),
)


    # -------------------------------------------------
    # BUILT-IN WORK SERVICES
    # -------------------------------------------------

    def register_builtin_work_services(self):

        self.work_service_registry.register(
            name="data_quality",
            category="data",
            description=(
                "Profile, clean, validate, reconcile, and analyze datasets."
            ),
            capability="data_intelligence",
            executor="data_job_orchestrator",
            inputs=[
                "CSV or JSON dataset"
            ],
            deliverables=[
                "cleaned dataset",
                "data quality report"
            ],
            verification=[
                "validation",
                "quality scoring",
                "anomaly detection",
                "source preservation"
            ],
            risk_level="low",
            autonomy="approval_required",
            matching_skills=[
                "data_cleaning",
                "data_validation",
                "data_quality",
                "data_analysis"
            ]
        )

        self.work_service_registry.register(
            name="web_data_extraction",
            category="data",
            description=(
                "Extract bounded structured JSON-LD data from explicitly "
                "supplied public HTTP/HTTPS URLs and pass the resulting "
                "dataset through the existing data-quality pipeline."
            ),
            capability="web_data_extraction",
            executor="web_data_extraction_executor",
            inputs=[
                "HTTP or HTTPS URLs",
                "output_path",
                "report_path",
                "max_pages",
                "max_records_per_page",
            ],
            deliverables=[
                "cleaned dataset",
                "data quality report",
            ],
            verification=[
                "source preservation",
                "validation",
                "quality scoring",
                "anomaly detection",
            ],
            risk_level="medium",
            autonomy="approval_required",
            matching_skills=[
                "web_data_extraction",
                "web_scraping",
                "data_extraction",
                "data_cleaning",
                "data_validation",
            ],
        )

        self.work_service_registry.register(
            name="coding_work",
            category="coding",
            description=(
                "Analyze, debug, repair, develop, and test software projects."
            ),
            capability="coding",
            executor="coding_work_executor",
            inputs=[
                "problem",
                "project_path",
                "target_file",
                "old_text",
                "new_text",
                "approval",
                "test_path",
            ],
            deliverables=[
                "modified project workspace",
                "verification report",
                "test evidence",
            ],
            verification=[
                "Python syntax verification",
                "project tests",
                "evidence evaluation",
                "verification record",
                "learning eligibility",
            ],
            risk_level="high",
            autonomy="approval_required",
            matching_skills=[
                "debugging",
                "bug_fixing",
                "software_development",
                "testing",
                "repository_analysis",
            ]
        )


    # -------------------------------------------------
    # MAINTENANCE TARGETS
    # -------------------------------------------------

    def register_builtin_maintenance_targets(self):

        self.maintenance_engine.register_target(
            name="xyfuss_system",
            target_type="system",
            description=(
                "Xyfuss system health and stability."
            ),
            actions=[
                "inspect",
                "scan",
                "diagnose",
                "verify",
                "report",
            ],
            handler=self._maintain_xyfuss_system,
        )

        self.maintenance_engine.register_target(
            name="project_registry",
            target_type="project",
            description=(
                "Projects registered with Xyfuss."
            ),
            actions=[
                "inspect",
                "verify",
                "report",
            ],
            handler=self._maintain_project_registry,
        )

    # -------------------------------------------------
    # MAINTENANCE HANDLERS
    # -------------------------------------------------

    def _maintain_xyfuss_system(
        self,
        action,
        context=None
    ):

        if action == "inspect":

            return self.maintenance.inspect()

        if action == "scan":

            return self.stability.preflight(
                self.registry
            )

        if action == "diagnose":

            return {
                "status": "ready",
                "message": (
                    "Use failure history and "
                    "diagnose command for failures."
                )
            }

        if action == "verify":

            recovery = (
                self.recovery.recovery_readiness()
            )

            return {
                "stability": self.stability.summary(),
                "recovery": recovery,
            }

        if action == "report":

            return self.maintenance.inspect()

        return {
            "status": "unsupported"
        }

    def _maintain_project_registry(
        self,
        action,
        context=None
    ):

        if action == "inspect":

            return {
                "status": "available",
                "projects": True,
            }

        if action == "verify":

            return {
                "status": "verified",
                "service": "project_tracker",
            }

        if action == "report":

            return {
                "status": "ready",
                "service": "project_tracker",
            }

        return {
            "status": "registered_only"
        }

    # -------------------------------------------------
    # EVENTS
    # -------------------------------------------------

    def _handle_event(
        self,
        event_name,
        data
    ):

        try:

            self.event_history.record(
                event_name,
                data
            )

        except Exception as error:

            print(
                f"[EVENT HISTORY ERROR] {error}"
            )

        try:

            self.audit_log.record(
                event_name,
                "event",
                data
            )

        except Exception as error:

            print(
                f"[AUDIT ERROR] {error}"
            )

        # -------------------------------------------------
        # PAYMENT → OPPORTUNITY CONNECTION
        # -------------------------------------------------

        if event_name == "payment_verified":

            try:

                result = (
                    self.opportunity_intelligence
                    .handle_payment_verified(data)
                )

                if result is False:
                    print(
                        "[OPPORTUNITY PAYMENT] "
                        "No matching opportunity was updated."
                    )

            except Exception as error:

                print(
                    "[OPPORTUNITY PAYMENT ERROR] "
                    f"{error}"
                )

        important_events = {
            "feature_created",
            "plugin_loaded",
            "plugin_installed",
            "backup_created",
            "backup_failed",
            "integrity_failed",
            "tests_failed",
            "restore_completed",
            "revenue_received",
            "stability_failure",
            "maintenance_failed",
        }

        if event_name in important_events:

            title = event_name.replace(
                "_",
                " "
            ).title()

            message = (
                "Xyfuss event detected: "
                f"{event_name}"
            )

            try:

                self.notifications.notify(
                    title,
                    message
                )

            except Exception as error:

                print(
                    f"[NOTIFICATION ERROR] "
                    f"{error}"
                )

    # -------------------------------------------------
    # FEATURE COMMANDS
    # -------------------------------------------------

    def add_feature_command(self):

        print(
            "\n===== XYFUSS FEATURE BUILDER ====="
        )

        name = input(
            "Feature name: "
        ).strip()

        purpose = input(
            "Feature purpose: "
        ).strip()

        if not name:

            print(
                "Feature name is required."
            )

            return

        if not purpose:

            print(
                "Feature purpose is required."
            )

            return

        self.feature_manager.add_feature(
            name,
            purpose
        )

    def feature_status_command(self):

        name = input(
            "Feature name: "
        ).strip()

        if not name:

            print(
                "Feature name is required."
            )

            return

        self.feature_manager.feature_status(
            name
        )

    # -------------------------------------------------
    # DATA PROFILING
    # -------------------------------------------------

    def profile_data_command(self):

        path = input(
            "CSV/JSON path: "
        ).strip()

        if not path:

            print(
                "Data path is required."
            )

            return

        try:

            profile = self.data_profiler.profile(
                path
            )

            self.data_profiler.show(
                profile
            )

        except Exception as error:

            traceback_text = (
                traceback.format_exc()
            )

            report = self.stability.diagnose(
                "data_profiler",
                error,
                {
                    "operation": "profile_data",
                    "path": path,
                },
                traceback_text
            )

            self.failure_analyzer.show_report(
                report
            )

    # -------------------------------------------------
    # DATA CLEANING
    # -------------------------------------------------

    def clean_data_command(self):

        print(
            "\n===== XYFUSS DATA CLEANER ====="
        )

        input_path = input(
            "Input CSV/JSON path: "
        ).strip()

        if not input_path:

            print(
                "Input path is required."
            )

            return

        output_path = input(
            "Output path (leave blank for automatic): "
        ).strip()

        if not output_path:

            output_path = None

        try:

            result = self.data_cleaner.clean(
                input_path,
                output_path=output_path
            )

            self.data_cleaner.show_report(
                result["report"]
            )

        except Exception as error:

            traceback_text = (
                traceback.format_exc()
            )

            report = self.stability.diagnose(
                "data_cleaner",
                error,
                {
                    "operation": "clean_data",
                    "input_path": input_path,
                    "output_path": output_path,
                },
                traceback_text
            )

            self.failure_analyzer.show_report(
                report
            )

    # -------------------------------------------------
    # DATA VALIDATION
    # -------------------------------------------------

    def validate_data_command(self):

        print(
            "\n===== XYFUSS DATA VALIDATOR ====="
        )

        input_path = input(
            "CSV/JSON path: "
        ).strip()

        if not input_path:

            print(
                "Data path is required."
            )

            return

        try:

            report = self.data_validator.validate(
                input_path
            )

            self.data_validator.quality_score(
                report
            )

            self.data_validator.show_report(
                report
            )

        except Exception as error:

            traceback_text = (
                traceback.format_exc()
            )

            diagnostic = self.stability.diagnose(
                "data_validator",
                error,
                {
                    "operation": "validate_data",
                    "path": input_path,
                },
                traceback_text
            )

            self.failure_analyzer.show_report(
                diagnostic
            )

    # -------------------------------------------------
    # DATA RECONCILIATION
    # -------------------------------------------------

    def reconcile_data_command(self):

        print(
            "\n===== XYFUSS DATA RECONCILER ====="
        )

        source_a = input(
            "Source A CSV/JSON path: "
        ).strip()

        if not source_a:

            print(
                "Source A path is required."
            )

            return

        source_b = input(
            "Source B CSV/JSON path: "
        ).strip()

        if not source_b:

            print(
                "Source B path is required."
            )

            return

        key = input(
            "Matching key column: "
        ).strip()

        if not key:

            print(
                "Matching key is required."
            )

            return

        compare_fields_raw = input(
            "Fields to compare "
            "(comma-separated, blank = all): "
        ).strip()

        if compare_fields_raw:

            compare_fields = [
                field.strip()
                for field in (
                    compare_fields_raw.split(
                        ","
                    )
                )
                if field.strip()
            ]

        else:

            compare_fields = None

        try:

            report = self.data_reconciler.reconcile(
                source_a,
                source_b,
                key,
                compare_fields=compare_fields
            )

            self.data_reconciler.show_report(
                report
            )

        except Exception as error:

            traceback_text = (
                traceback.format_exc()
            )

            diagnostic = self.stability.diagnose(
                "data_reconciler",
                error,
                {
                    "operation": "reconcile_data",
                    "source_a": source_a,
                    "source_b": source_b,
                    "matching_key": key,
                    "compare_fields": compare_fields,
                },
                traceback_text
            )

            self.failure_analyzer.show_report(
                diagnostic
            )

    # -------------------------------------------------
    # DATA ANOMALY DETECTION
    # -------------------------------------------------

    def analyze_anomalies_command(self):

        print(
            "\n===== XYFUSS ANOMALY DETECTOR ====="
        )

        input_path = input(
            "CSV/JSON path: "
        ).strip()

        if not input_path:

            print(
                "Data path is required."
            )

            return

        try:

            report = (
                self.data_anomaly_detector.detect(
                    input_path
                )
            )

            self.data_anomaly_detector.show_report(
                report
            )

        except Exception as error:

            traceback_text = (
                traceback.format_exc()
            )

            diagnostic = self.stability.diagnose(
                "data_anomaly_detector",
                error,
                {
                    "operation": "analyze_anomalies",
                    "path": input_path,
                },
                traceback_text
            )

            self.failure_analyzer.show_report(
                diagnostic
            )

    # -------------------------------------------------
    # -------------------------------------------------
    # PROJECT UNDERSTANDING
    # -------------------------------------------------

    # -------------------------------------------------
    # REPOSITORY INTELLIGENCE
    # -------------------------------------------------
    def show_evolution_status(self):
        """Show the connected Evolution Architect service status."""
        print("\n===== XYFUSS EVOLUTION ARCHITECT =====")
        print(json.dumps(self.evolution_architect.status(), indent=2))

    def run_evolution_assessment(self):
        """Run a read-only self-assessment and print the recommendations."""
        print("\n===== XYFUSS EVOLUTION ASSESSMENT =====")
        report = self.evolution_architect.assess()
        print(json.dumps(report, indent=2))

    def prepare_evolution_build_plan(self):
        """Prepare, but do not execute, a plan for one recommendation."""
        recommendation_id = input(
            "Recommendation ID from 'evolution assess': "
        ).strip()
        try:
            plan = self.evolution_architect.prepare_build_plan(
                recommendation_id
            )
            print(json.dumps(plan, indent=2))
        except (TypeError, ValueError) as error:
            print(f"Cannot prepare build plan: {error}")

    def show_evolution_build_status(self):
        """Show the controlled build coordinator and pending proposal count."""
        print("\n===== XYFUSS EVOLUTION BUILD STATUS =====")
        print(json.dumps(
            self.evolution_build_coordinator.status(),
            indent=2,
        ))

    def prepare_evolution_build_proposal(self):
        """Ask the configured coding provider for a proposal inside the runtime workspace."""
        recommendation_id = input("Recommendation ID: ").strip()
        project_path = input(
            "Project path inside data/runtime_workspace: "
        ).strip()
        try:
            result = self.evolution_build_coordinator.prepare_from_provider(
                recommendation_id,
                project_path,
            )
            print(json.dumps(result, indent=2))
        except (TypeError, ValueError) as error:
            print(f"Cannot prepare Evolution proposal: {error}")

    def decide_evolution_build(self):
        """Record an explicit human decision for a pending Evolution proposal."""
        approval_token = input("Approval token: ").strip()
        decision = input("Decision (accept/decline): ").strip().lower()
        try:
            result = self.evolution_build_coordinator.decide(
                approval_token,
                decision,
            )
            print(json.dumps(result, indent=2))
        except (TypeError, ValueError) as error:
            print(f"Cannot record Evolution decision: {error}")

    def execute_evolution_build(self):
        """Execute a proposal only after its scoped approval is validated."""
        approval_id = input("Approved change ID: ").strip()
        result = self.evolution_build_coordinator.execute_approved_change(
            approval_id
        )
        print(json.dumps(result, indent=2))

    def analyze_repository_command(self):
        print("\n===== XYFUSS REPOSITORY INTELLIGENCE =====")

        project_path = input(
            "Repository path (leave blank for current project): "
        ).strip()

        if not project_path:
            project_path = "."

        try:
            result = self.repository_intelligence.analyze(
                project_path
            )

            project = result.get("project", {})
            dependencies = result.get("dependencies", {})
            architecture = result.get("architecture", [])
            entry_points = result.get("entry_points", [])
            connectivity = result.get("connectivity", {})

            print("\n===== REPOSITORY INTELLIGENCE RESULT =====")
            print("Project:", project.get("name"))
            print("Path:", project.get("path"))
            print(
                "Internal dependencies:",
                dependencies.get("internal_count", 0)
            )
            print(
                "External dependencies:",
                dependencies.get("external_count", 0)
            )
            print("Entry points:", len(entry_points))
            print("Architecture groups:", len(architecture))
            print(
                "Highly connected modules:",
                len(connectivity.get("high_connectivity", []))
            )
            print(
                "Isolated modules:",
                len(connectivity.get("isolated", []))
            )
            print(
                "Investigation priorities:",
                len(result.get("investigation_priorities", []))
            )

        except Exception as error:
            print(
                "\nRepository intelligence failed:",
                type(error).__name__,
                error
            )

    def understand_project_command(self):

        print("\n===== XYFUSS PROJECT UNDERSTANDING =====")

        project_path = input(
            "Project path (leave blank for current project): "
        ).strip()

        if not project_path:
            project_path = "."

        try:

            result = self.project_understanding.understand(
                project_path
            )

            project = result.get(
                "project",
                {}
            )

            scan = result.get(
                "project_scan",
                {}
            )

            components = result.get(
                "components",
                []
            )

            relationships = result.get(
                "relationships",
                {}
            )

            signals = result.get(
                "signals",
                []
            )

            print("\n===== UNDERSTANDING RESULT =====")

            print(
                "Project:",
                project.get("name")
            )

            print(
                "Path:",
                project.get("path")
            )

            print(
                "Project scan:",
                scan
            )

            print(
                "Python components:",
                len(components)
            )

            print(
                "Import relationships:",
                len(
                    relationships.get(
                        "imports",
                        []
                    )
                )
            )

            print(
                "Signals:",
                signals
            )

            print(
                "Status: COMPLETED"
            )

        except Exception as error:

            print(
                "Status: FAILED"
            )

            print(
                "Error:",
                error
            )


    # -------------------------------------------------
    # DATA QUALITY JOB
    # -------------------------------------------------

    def show_data_job_status(self):

        print(
            "\n===== XYFUSS DATA JOB STATUS ====="
        )

        status = self.data_job_orchestrator.status()

        for key, value in status.items():
            label = key.replace("_", " ").title()
            print(
                f"{label}: {value}"
            )

        print()

    def run_data_job_command(self):

        print(
            "\n===== XYFUSS DATA QUALITY JOB ====="
        )

        input_path = input(
            "Input CSV/JSON path: "
        ).strip()

        if not input_path:

            print(
                "Input path is required."
            )

            return

        output_path = input(
            "Output path (leave blank for automatic): "
        ).strip()

        if not output_path:

            output_path = None

        report_path = input(
            "Report path (leave blank for automatic): "
        ).strip()

        if not report_path:

            report_path = None

        try:

            result = self.data_job_orchestrator.run(
                input_path,
                output_path=output_path,
                report_path=report_path,
            )

            print(
                "\n===== DATA JOB RESULT ====="
            )

            print(
                "Status:",
                result.get("status")
            )

            print(
                "Input:",
                result.get("input_path")
            )

            print(
                "Output:",
                result.get("output_path")
            )

            print(
                "Report:",
                result.get("report_path")
            )

            print(
                "Summary:",
                result.get("summary")
            )

        except Exception as error:

            traceback_text = (
                traceback.format_exc()
            )

            diagnostic = self.stability.diagnose(
                "data_job_orchestrator",
                error,
                {
                    "operation": "run_data_job",
                    "input_path": input_path,
                    "output_path": output_path,
                    "report_path": report_path,
                },
                traceback_text
            )

            self.failure_analyzer.show_report(
                diagnostic
            )

    # DIAGNOSTICS
    # -------------------------------------------------

    def diagnose_failure(self):

        print(
            "\n===== XYFUSS FAILURE DIAGNOSTIC ====="
        )

        component = input(
            "Component: "
        ).strip()

        message = input(
            "Error message: "
        ).strip()

        if not component or not message:

            print(
                "Component and error message "
                "are required."
            )

            return

        report = self.failure_analyzer.analyze(
            component,
            RuntimeError(message),
            {
                "source": "manual_diagnostic"
            }
        )

        self.failure_analyzer.show_report(
            report
        )

    def show_failure_history(self):

        self.stability.show_errors()

    # -------------------------------------------------
    # CONFIGURATION INTEGRATION
    # -------------------------------------------------

    def _backup_configuration_change(
        self,
        reason
    ):
        return self.backup.create_snapshot(
            reason=f"configuration_change_{reason}"
        )

    def _publish_configuration_event(
        self,
        event
    ):
        event_name = event.get(
            "type",
            "configuration_changed"
        )

        self.event_bus.publish(
            event_name,
            event
        )

    # -------------------------------------------------
    # DISPLAY / COMMANDS
    # -------------------------------------------------

    def consult_all_specialists(self):
        """Collect one client request and print the honest multi-agent report."""
        request = input("\nWhat does the client need help with? ").strip()
        if not request:
            print("\nNo request entered. Nothing was dispatched.")
            return

        report = self.central_intelligence.consult(request)
        print("\n===== CENTRAL INTELLIGENCE CONSULTATION =====")
        print(f"Task: {report['task_id']}")
        print(f"Specialists accounted for: {report['specialists_consulted']}")
        print(f"Specialists with handlers: {report['specialists_with_handlers']}")
        print(f"Not yet implemented: {len(report['specialists_not_implemented'])}")
        for item in report["reports"]:
            print(f"\n{item['name']} [{item['status'].upper()}]")
            print(f"  {item['summary']}")
            for limitation in item["limitations"]:
                print(f"  Limitation: {limitation}")
        print("\n===== CENTRAL INTELLIGENCE LIMITATIONS =====")
        for limitation in report["limitations"]:
            print(f"- {limitation}")

    def talk_to_xyfuss(self):
        """Receive one natural-language message and return the kernel-wide report."""
        message = input("\nTalk to XYFUSS: ").strip()
        if not message:
            print("\nPlease enter a message so XYFUSS can understand what you need.")
            return
        try:
            result = self.conversation_gateway.respond(message)
        except Exception as error:
            print(f"\nXYFUSS could not complete the conversation: {error}")
            return
        print("\n===== XYFUSS RESPONSE =====")
        print(result["answer"])
        print(
            f"\nSpecialists consulted: {result['specialists_consulted']} "
            f"| Active handlers: {result['specialists_with_handlers']}"
        )
        if result["limitations"]:
            print("\nSystem limitations:")
            for limitation in result["limitations"]:
                print(f"- {limitation}")

    def show_specialists(self):
        """List the canonical specialist identities and current handler status."""
        active_agent_ids = {
            definition["agent_id"]
            for definition in list_default_agent_definitions()
            if self.agent_coordinator.has_handler(definition["agent_id"])
        }

        print("\n===== XYFUSS SPECIALIST AGENTS =====")
        for definition in list_default_agent_definitions():
            status = (
                "ACTIVE HANDLER"
                if definition["agent_id"] in active_agent_ids
                else "CATALOGUED - NOT YET IMPLEMENTED"
            )
            print(f"\n{definition['name']} [{status}]")
            print(f"  {definition['description']}")
            aliases = self.agent_coordinator.handler_names(definition["agent_id"])
            print(f"  Handler names: {', '.join(aliases)}")

        print("\nCentral Intelligence coordinates fifteen domain specialists and the cross-domain information agent; it is not counted as a specialist.")
        print("Catalogue status does not mean an agent is fully implemented.")

    def show_capabilities(self):

        self.capability_registry.show()

    def show_authentication_status(self):
        """Show current Xyfuss authentication state."""
        status = self.authentication.status()

        print("\n===== XYFUSS AUTHENTICATION STATUS =====")
        print(f"Configured: {status['configured']}")
        print(f"Authenticated: {status['authenticated']}")
        print(f"Username: {status['username']}")
        print(f"Failed attempts: {status['failed_attempts']}")
        print(f"Session active: {status['session_active']}")

    def setup_authentication(self):
        """Create the initial local authentication identity."""
        if self.authentication.is_configured():
            print("\nAuthentication is already configured.")
            return

        username = input("Username: ").strip()
        password = getpass.getpass("Password: ")
        confirmation = getpass.getpass("Confirm password: ")

        if password != confirmation:
            print("\nAuthentication setup failed: passwords do not match.")
            return

        try:
            self.authentication.setup(username, password)
        except (ValueError, RuntimeError) as error:
            print(f"\nAuthentication setup failed: {error}")
            return

        print("\n✓ Authentication identity created successfully.")

    def login_authentication(self):
        """Authenticate the Xyfuss operator."""
        username = input("Username: ").strip()
        password = getpass.getpass("Password: ")

        try:
            result = self.authentication.login(username, password)
        except RuntimeError as error:
            print(f"\nAuthentication failed: {error}")
            return

        if result:
            print(
                f"\n✓ Authentication successful. "
                f"Welcome, {self.authentication.username}."
            )
        else:
            print("\n✗ Authentication failed.")

    def recover_authentication(self):
        """Recover the local Xyfuss authentication credential."""
        if not self.authentication.is_configured():
            print("\nAuthentication is not configured.")
            return

        confirmation = input(
            "Type 'RESET PASSWORD' to confirm local credential recovery: "
        ).strip()

        if confirmation != "RESET PASSWORD":
            print("\nAuthentication recovery cancelled.")
            return

        password = getpass.getpass("New password: ")
        password_confirmation = getpass.getpass(
            "Confirm new password: "
        )

        if password != password_confirmation:
            print("\nAuthentication recovery failed: passwords do not match.")
            return

        try:
            self.authentication.reset_password(password)
        except (ValueError, RuntimeError) as error:
            print(f"\nAuthentication recovery failed: {error}")
            return

        print("\n✓ Authentication recovery completed successfully.")

    def logout_authentication(self):
        """End the current authentication session."""
        if not self.authentication.is_authenticated():
            print("\nNo active authentication session.")
            return

        self.authentication.logout()
        print("\n✓ Authentication session ended.")

    def copilot_business_status(self):
        """Show business status through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "business_management",
            action="status",
        )

        print("\n===== COPILOT BUSINESS STATUS =====")
        print(result)

    def copilot_business_list_customers(self):
        """List customers through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "business_management",
            action="list_customers",
        )

        print("\n===== COPILOT BUSINESS CUSTOMERS =====")
        print(result)

    def copilot_business_list_leads(self):
        """List leads through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "business_management",
            action="list_leads",
        )

        print("\n===== COPILOT BUSINESS LEADS =====")
        print(result)

    def copilot_business_list_opportunities(self):
        """List opportunities through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "business_management",
            action="list_opportunities",
        )

        print("\n===== COPILOT BUSINESS OPPORTUNITIES =====")
        print(result)

    def copilot_business_find_opportunities(self):
        """Find opportunities through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "business_management",
            action="find_opportunities",
        )

        print("\n===== COPILOT BUSINESS OPPORTUNITY SEARCH =====")
        print(result)

    def copilot_business_deadline_opportunities(self):
        """List deadline-related opportunities through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "business_management",
            action="deadline_opportunities",
        )

        print("\n===== COPILOT BUSINESS DEADLINE OPPORTUNITIES =====")
        print(result)

    def copilot_project_management_status(self):
        """Show project-management status through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "project_management",
            action="status",
        )

        print("\n===== COPILOT PROJECT MANAGEMENT STATUS =====")
        print(result)

    def copilot_project_management_view_tasks(self):
        """View tasks through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "project_management",
            action="view_tasks",
        )

        print("\n===== COPILOT PROJECT MANAGEMENT TASKS =====")
        print(result)

    def copilot_project_management_suggestions(self):
        """Suggest next tasks through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "project_management",
            action="suggestions",
        )

        print("\n===== COPILOT PROJECT MANAGEMENT SUGGESTIONS =====")
        print(result)

    def copilot_project_management_add_task(self):
        """Add a task through the authenticated Copilot bridge."""
        task = input("Task: ").strip()
        priority = input("Priority (high/medium/low): ").strip()

        result = self.copilot_bridge.execute(
            "project_management",
            action="add_task",
            task=task,
            priority=priority,
        )

        print("\n===== COPILOT PROJECT MANAGEMENT ADD TASK =====")
        print(result)

    def copilot_project_management_update_progress(self):
        """Update task progress through the authenticated Copilot bridge."""
        number = input("Task number: ").strip()
        progress = input("Progress (0-100): ").strip()

        result = self.copilot_bridge.execute(
            "project_management",
            action="update_progress",
            number=number,
            progress=progress,
        )

        print("\n===== COPILOT PROJECT MANAGEMENT UPDATE PROGRESS =====")
        print(result)

    def copilot_data_intelligence_status(self):
        """Show data-intelligence status through the authenticated Copilot bridge."""
        result = self.copilot_bridge.execute(
            "data_intelligence",
            action="status",
        )

        print("\n===== COPILOT DATA INTELLIGENCE STATUS =====")
        print(result)

    def copilot_data_intelligence_run(self):
        """Run a data-quality job through the authenticated Copilot bridge."""

        input_path = input(
            "Input CSV/JSON path: "
        ).strip()

        if not input_path:
            print("Input path is required.")
            return

        output_path = input(
            "Output path (leave blank for automatic): "
        ).strip()

        report_path = input(
            "Report path (leave blank for automatic): "
        ).strip()

        result = self.copilot_bridge.execute(
            "data_intelligence",
            action="run",
            input_path=input_path,
            output_path=output_path or None,
            report_path=report_path or None,
        )

        print("\n===== COPILOT DATA INTELLIGENCE JOB =====")
        print(result)

    def show_configuration(self):

        self.configuration.show()

    def show_memory(self):

        self.memory.show_all()

    def show_tasks(self):

        self.task_manager.view_tasks()

    def show_task_status(self):

        self.task_manager.show_status()

    def show_task_suggestions(self):

        self.task_manager.show_suggestions()

    def update_task_progress(self):

        self.task_manager.update_progress()

    def show_memory_status(self):

        status = self.memory.status()

        print(
            "\n===== XYFUSS MEMORY STATUS ====="
        )

        print(
            "State:",
            status["state"]
        )

        print(
            "Version:",
            status["version"]
        )

        print(
            "Valid:",
            status["valid"]
        )

        print(
            "Records:",
            status["record_count"]
        )

        print(
            "Verified Records:",
            status["verified_records"]
        )

        print(
            "Record Types:",
            status["record_types"]
        )

        if status["errors"]:

            print(
                "\n===== MEMORY ERRORS ====="
            )

            for error in status["errors"]:
                print(
                    "✗",
                    error
                )

        if status["last_error"]:
            print(
                "Last Error:",
                status["last_error"]
            )

    def search_memory(self):

        word = input(
            "Memory search: "
        ).strip()

        if not word:
            print(
                "Search term is required."
            )
            return

        self.memory.search(word)

    def show_configuration_status(self):

        status = self.configuration.status()

        print(
            "\n===== XYFUSS CONFIGURATION STATUS ====="
        )

        print(
            "Environment:",
            status["environment"]
        )

        print(
            "Version:",
            status["version"]
        )

        print(
            "Valid:",
            status["valid"]
        )

        print(
            "Loaded from file:",
            status["loaded_from_file"]
        )

        print(
            "Settings:",
            status["settings_count"]
        )

        print(
            "Backup Hook:",
            status["backup_hook_connected"]
        )

        print(
            "Event Hook:",
            status["event_hook_connected"]
        )

        if status["errors"]:

            print(
                "\n===== CONFIGURATION ERRORS ====="
            )

            for error in status["errors"]:
                print(
                    "✗",
                    error
                )

    def show_stability(self):

        self.stability.show()

    def show_recovery(self):

        self.recovery.status()

    def create_recovery_point(self):

        reason = input(
            "Recovery point reason: "
        ).strip()

        if not reason:

            reason = "manual_recovery_point"

        point = self.recovery.create_recovery_point(
            reason
        )

        if point:

            print(
                "✓ Recovery point created and registered."
            )

    def show_maintenance(self):

        self.maintenance.show()

    def show_maintenance_targets(self):

        self.maintenance_engine.show_targets()

    def show_impact(self):

        self.impact_engine.show_summary()

    def show_impact_records(self):

        self.impact_engine.list_records()

    def show_revenue(self):

        self.revenue_tracker.show_summary()

    def show_revenue_transactions(self):

        self.revenue_tracker.list_transactions()

    def show_verified_learning(self):
        """Display existing verified successful learning without changing records."""
        retriever = LearningRetriever("data")
        records = retriever.retrieve(query="learning", limit=10)

        print("\n===== VERIFIED LEARNING =====")
        if not records:
            print("No matching verified successful learning records were found.")
            print("Learning storage:", retriever.status()["learning_file"])
            return

        for index, record in enumerate(records, start=1):
            print(f"\n{index}.")
            print(json.dumps(record, ensure_ascii=False, indent=2))

        print(f"\nDisplayed {len(records)} verified learning record(s).")

    def prepare_work_mission_interactively(self):
        """Prepare an existing mission only through the mission runner."""
        orchestrator = getattr(
            self, "autonomous_work_orchestrator", None
        )
        runner = getattr(
            self, "autonomous_work_mission_runner", None
        )

        print("\n===== PREPARE WORK MISSION =====")

        missions = getattr(orchestrator, "missions", None)
        if not isinstance(missions, list):
            print("Mission records are unavailable.")
            print("No mission was changed or executed.")
            return

        if not missions:
            print("No existing missions were found.")
            print("Investigate an opportunity before preparing a mission.")
            return

        for mission in missions:
            if not isinstance(mission, dict):
                continue
            print("\n----------------------------------------")
            print("Mission ID:", mission.get("mission_id", "unknown"))
            print("Opportunity ID:", mission.get("opportunity_id", "unknown"))
            print("Lane:", mission.get("lane", "unknown"))
            print("State:", mission.get("state", "unknown"))
            print("Next action:", mission.get("next_action", "unknown"))

        mission_id = input(
            "\nEnter the existing mission ID to prepare "
            "(or press Enter to cancel): "
        ).strip()
        if not mission_id:
            print("Preparation cancelled. No mission was changed.")
            return

        if runner is None:
            print("Mission preparation is unavailable: runner not configured.")
            return

        result = runner.prepare_mission(mission_id)
        if not isinstance(result, dict):
            print("Mission preparation returned an invalid response.")
            return

        status = result.get("status", "unknown")
        print("\nPreparation status:", status)

        mission = result.get("mission")
        if isinstance(mission, dict):
            print("Mission ID:", mission.get("mission_id", mission_id))
            print("Mission state:", mission.get("state", "unknown"))
            print("Next action:", mission.get("next_action", "unknown"))

        if status == "prepared":
            print("Mission plan prepared. Human approval is still required.")
        elif result.get("reason"):
            print("Reason:", result["reason"])
        elif status in {"blocked", "not_found", "not_ready"}:
            print("The mission was not prepared.")

        print("This command does not approve, execute, or deliver work.")

    def execute_work_mission_interactively(self):
        """Request separate execution approval or execute after approval."""
        orchestrator = getattr(
            self, "autonomous_work_orchestrator", None
        )
        runner = getattr(
            self, "autonomous_work_mission_runner", None
        )

        print("\n===== EXECUTE APPROVED WORK MISSION =====")

        missions = getattr(orchestrator, "missions", None)
        if not isinstance(missions, list):
            print("Mission records are unavailable.")
            print("No work was executed.")
            return

        if not missions:
            print("No existing missions were found.")
            print("Investigate an opportunity before continuing.")
            return

        for mission in missions:
            if not isinstance(mission, dict):
                continue
            print("\n----------------------------------------")
            print("Mission ID:", mission.get("mission_id", "unknown"))
            print("Opportunity ID:", mission.get("opportunity_id", "unknown"))
            print("State:", mission.get("state", "unknown"))
            print("Next action:", mission.get("next_action", "unknown"))

        if runner is None:
            print("Mission execution is unavailable: runner not configured.")
            return

        mission_id = input(
            "\nEnter the authorized mission ID (or press Enter to cancel): "
        ).strip()
        if not mission_id:
            print("Cancelled. No work was executed.")
            return

        print("\nChoose an action:")
        print("1. Request separate execution approval")
        print("2. Execute using an already-approved execution request")
        action = input("Choose 1 or 2 (or press Enter to cancel): ").strip()

        if action not in {"1", "2"}:
            print("Cancelled. No work was executed.")
            return

        raw_inputs = input(
            "Enter the work inputs as a JSON object (blank means {}): "
        ).strip()
        if not raw_inputs:
            inputs = {}
        else:
            try:
                inputs = json.loads(raw_inputs)
            except (json.JSONDecodeError, TypeError):
                print("Invalid JSON. No work was executed.")
                return

        if not isinstance(inputs, dict):
            print("Inputs must be a JSON object. No work was executed.")
            return

        if action == "1":
            result = runner.request_execution_approval(
                mission_id,
                inputs=inputs,
            )
            if not isinstance(result, dict):
                print("Approval request returned an invalid response.")
                return

            status = result.get("status", "unknown")
            print("\nExecution approval request status:", status)
            if result.get("approval_id"):
                print("Execution approval ID:", result["approval_id"])
            if result.get("reason"):
                print("Reason:", result["reason"])
            print("No work was executed by this approval-request step.")
            return

        approval_id = input(
            "Enter the separate execution approval ID: "
        ).strip()
        if not approval_id:
            print("Execution cancelled: approval ID is required.")
            return

        print(
            "\nWARNING: continuing asks Xyfuss to execute this mission "
            "using the supplied inputs and approval."
        )
        confirmation = input(
            'Type EXECUTE exactly to continue, or press Enter to cancel: '
        ).strip()
        if confirmation != "EXECUTE":
            print("Execution cancelled. No work was executed.")
            return

        result = runner.execute_authorized_mission(
            mission_id,
            inputs=inputs,
            approval_id=approval_id,
        )
        if not isinstance(result, dict):
            print("Execution returned an invalid response.")
            return

        print("\nExecution status:", result.get("status", "unknown"))
        if result.get("reason"):
            print("Reason:", result["reason"])
        if result.get("approval_id"):
            print("Approval ID:", result["approval_id"])


    def show_pending_approvals(self):
        """Display active human approval requests without changing them."""
        service = getattr(self, "approval_service", None)
        approvals = getattr(service, "approvals", None)

        print("\n===== PENDING HUMAN APPROVALS =====")
        if not isinstance(approvals, list):
            print("Approval records are unavailable.")
            return

        pending = []
        for record in approvals:
            if not isinstance(record, dict):
                continue
            if record.get("status") != "awaiting_approval":
                continue
            try:
                if service._is_expired(record):
                    continue
            except (AttributeError, TypeError, ValueError):
                print("Cannot safely determine approval expiry; review stopped.")
                return
            pending.append(record)

        if not pending:
            print("No active pending approval requests.")
            return

        for record in pending:
            print("\n----------------------------------------")
            print("Approval ID:", record.get("approval_id", "unknown"))
            print("Action:", record.get("action", "unknown"))
            print("Scope:", record.get("scope", "unspecified"))
            print("Opportunity ID:", record.get("opportunity_id") or "none")
            print("Risk:", record.get("risk") or "unspecified")
            print("Reason:", record.get("reason") or "not provided")
            print("Status: awaiting_approval")
            print("Expires at:", record.get("expires_at", "unknown"))

        print("\nReview only: no request was approved, rejected, or executed.")

    def show_work_capability_matches(self):
        """Review saved candidate-to-service matches without changing state."""
        candidates = getattr(
            getattr(self, "work_hunter", None),
            "candidates",
            [],
        )
        if not isinstance(candidates, list):
            candidates = []

        matcher = getattr(self, "work_service_matcher", None)

        print("\n===== WORK CAPABILITY MATCH REVIEW =====")
        print("Saved candidates:", len(candidates))
        print("Candidates shown:", min(len(candidates), 20))

        if not candidates:
            print("No saved work candidates were found.")
            print("No candidate was changed, approved, or executed.")
            return

        if matcher is None:
            print("Matching unavailable: WorkServiceMatcher is not configured.")
            print("No candidate was changed, approved, or executed.")
            return

        status = matcher.status()
        print("Registered services:", status.get("service_count", 0))

        if not status.get("services"):
            print("No registered services are available for matching.")

        displayed = 0

        for candidate in candidates[-20:]:
            if not isinstance(candidate, dict):
                continue

            displayed += 1
            skills = candidate.get("skills")
            if not isinstance(skills, list):
                skills = []

            metadata = candidate.get("metadata")
            if not isinstance(metadata, dict):
                metadata = {}

            specification = metadata.get("requirement_specification")
            if not isinstance(specification, dict):
                specification = {}

            print("\n----------------------------------------")
            print("Candidate ID:", candidate.get("candidate_id", "unknown"))
            print("Title:", candidate.get("title", "Untitled"))
            print("Source:", candidate.get("source", "unknown"))
            print(
                "Required skills:",
                ", ".join(
                    str(skill) for skill in skills if str(skill).strip()
                ) or "unknown or not supplied",
            )

            if not specification:
                print(
                    "Requirement specification: unavailable; "
                    "input compatibility cannot be confirmed."
                )
            else:
                print(
                    "Requirement investigation:",
                    specification.get("investigation_status", "unknown"),
                )
                unknowns = specification.get("unknowns", [])
                if isinstance(unknowns, list):
                    for unknown in unknowns:
                        if isinstance(unknown, str) and unknown.strip():
                            print("Unresolved requirement:", unknown)

            try:
                matches = matcher.match_opportunity(candidate)
            except (TypeError, ValueError, KeyError) as exc:
                print("Matching could not be completed:", str(exc))
                continue

            if not matches:
                print("No available registered services to compare.")
                continue

            for result in matches:
                print("\nService:", result.get("service") or "unnamed")
                print("Capability:", result.get("capability") or "unspecified")
                print("Skill coverage:", f"{result.get('coverage', 0.0):.0%}")
                print(
                    "Matched skills:",
                    ", ".join(result.get("matched_skills", [])) or "none",
                )
                print(
                    "Missing skills:",
                    ", ".join(result.get("missing_skills", []))
                    or "none identified",
                )

                compatibility = result.get("input_compatibility", {})
                if not isinstance(compatibility, dict):
                    compatibility = {}

                compatibility_status = compatibility.get("status", "unknown")
                print("Input compatibility:", compatibility_status)
                print(
                    "Input assessment:",
                    compatibility.get("reason", "not provided"),
                )
                print("Service risk:", result.get("risk_level", "unknown"))
                print(
                    "Autonomy:",
                    result.get("autonomy", "approval_required"),
                )

                if compatibility_status == "not_available":
                    match_label = (
                        "unconfirmed — requirement specification unavailable"
                    )
                elif result.get("match") is True:
                    match_label = "potential match — declared skills and inputs align; competence not verified"
                else:
                    match_label = "no or incomplete"

                print("Skill/input match:", match_label)

        if displayed == 0:
            print("No valid candidate records were available to display.")

        print(
            "\nReview only: a skill/input match is not proof of legitimacy, "
            "delivery ability, or payment. Missing information remains unresolved. "
            "No candidate was changed, approved, or executed."
        )

    def show_work_legitimacy(self):
        """Display saved legitimacy assessments without rerunning them."""
        candidates = getattr(self.work_hunter, "candidates", [])
        if not isinstance(candidates, list):
            candidates = []

        print("\n===== WORK OPPORTUNITY LEGITIMACY REVIEW =====")
        print("Saved candidates:", len(candidates))

        if not candidates:
            print("No saved work candidates were found.")
            return

        displayed = 0
        for candidate in candidates[-20:]:
            if not isinstance(candidate, dict):
                continue

            assessment = candidate.get("legitimacy_assessment")
            if not isinstance(assessment, dict):
                assessment = {}

            displayed += 1
            print("\n----------------------------------------")
            print("Candidate ID:", candidate.get("candidate_id", "unknown"))
            print("Title:", candidate.get("title", "Untitled"))
            print("Source:", candidate.get("source", "unknown"))
            print("URL:", candidate.get("url", ""))
            print("Assessment status:", assessment.get("status", "unknown"))
            print("Risk level:", assessment.get("risk_level", "unknown"))
            print("Confidence:", assessment.get("confidence", "unknown"))
            print("Recommendation:", assessment.get("recommendation", "unknown"))

            for field, label in (
                ("reasons", "Reason"),
                ("warning_signals", "Warning signal"),
                ("required_checks", "Required check"),
            ):
                values = assessment.get(field, [])
                if isinstance(values, list):
                    for value in values:
                        if isinstance(value, str) and value.strip():
                            print(f"{label}:", value)

            if not assessment:
                print("Assessment unavailable: no saved assessment was found.")

        if displayed == 0:
            print("No valid candidate records were available to display.")

        print(
            "\nReview only: these saved assessments do not prove a job is "
            "genuine, open, or payable. Human review and required approvals "
            "remain necessary. No candidate was changed."
        )

    def show_work_requirements(self):
        """Display saved requirement investigations without changing candidates."""
        candidates = getattr(self.work_hunter, "candidates", [])
        if not isinstance(candidates, list):
            candidates = []

        print("\n===== WORK REQUIREMENTS REVIEW =====")
        print("Saved candidates:", len(candidates))
        print("Candidates shown:", min(len(candidates), 20))

        if not candidates:
            print("No saved work candidates were found.")
            return

        displayed = 0

        fields = (
            ("requested_tasks", "Requested task"),
            ("required_inputs", "Required input"),
            ("required_deliverables", "Required deliverable"),
            ("output_format", "Output format"),
            ("workload", "Workload"),
            ("constraints", "Constraint"),
            ("client_instructions", "Client instruction"),
            ("acceptance_criteria", "Acceptance criterion"),
            ("payment_terms", "Payment term"),
            ("unknowns", "Unresolved question"),
        )

        def display_value(label, value):
            if value is None or value == "":
                return

            if isinstance(value, dict):
                print(label + ":")
                for key, item in value.items():
                    if item is not None and item != "":
                        print(f"  {key}: {item}")
            elif isinstance(value, (list, tuple)):
                for item in value:
                    if isinstance(item, (str, int, float)) and str(item).strip():
                        print(f"{label}: {item}")
                    elif isinstance(item, dict):
                        print(f"{label}:")
                        for key, detail in item.items():
                            if detail is not None and detail != "":
                                print(f"  {key}: {detail}")
            elif isinstance(value, (str, int, float)):
                print(f"{label}: {value}")

        for candidate in candidates[-20:]:
            if not isinstance(candidate, dict):
                continue

            metadata = candidate.get("metadata")
            if not isinstance(metadata, dict):
                metadata = {}

            specification = metadata.get("requirement_specification")
            if not isinstance(specification, dict):
                specification = {}

            displayed += 1
            print("\n----------------------------------------")
            print("Candidate ID:", candidate.get("candidate_id", "unknown"))
            print("Title:", candidate.get("title", "Untitled"))
            print("Source:", candidate.get("source", "unknown"))
            print("URL:", candidate.get("url", ""))
            print(
                "Investigation status:",
                specification.get(
                    "investigation_status",
                    candidate.get("investigation_status", "unavailable"),
                ),
            )
            print(
                "Confidence:",
                specification.get(
                    "confidence",
                    candidate.get("investigation_confidence", "unknown"),
                ),
            )

            display_value("Deadline", specification.get("deadline"))

            for key, label in fields:
                display_value(label, specification.get(key))

            evidence = specification.get("evidence", [])
            if isinstance(evidence, list):
                for item in evidence:
                    if isinstance(item, dict):
                        display_value("Evidence", item)

            if not specification:
                print(
                    "Requirement specification unavailable. "
                    "No investigation was rerun."
                )
                unknowns = candidate.get("unknown_requirements", [])
                display_value("Saved unresolved requirement", unknowns)

        if displayed == 0:
            print("No valid candidate records were available to display.")

        print(
            "\nReview only: findings are extracted from saved information, "
            "not confirmed client instructions. Missing information remains "
            "unresolved. No candidate was changed, approved, or executed."
        )

    def _format_work_compensation(self, record):
        """Report compensation without presenting undisclosed pay as zero."""
        if not isinstance(record, dict):
            return "Unknown / not disclosed"

        metadata = record.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}

        compensation = metadata.get("compensation")
        if not isinstance(compensation, dict):
            compensation = {}

        status = str(compensation.get("status", "")).strip().lower()

        def positive_amount(value):
            try:
                number = float(value)
                return number if number > 0 else None
            except (TypeError, ValueError):
                return None

        low = positive_amount(compensation.get("amount_min"))
        high = positive_amount(compensation.get("amount_max"))

        if status == "unknown":
            return "Unknown / not disclosed"

        if status in {"ambiguous", "ambiguous_currency", "unknown_currency"}:
            if low is None:
                low = positive_amount(record.get("estimated_amount"))
            amounts = ""
            if low is not None:
                amounts = f"{low:g}"
                if high is not None and high != low:
                    amounts += f"–{high:g}"
                amounts += " "
            label = (
                "currency ambiguous"
                if status in {"ambiguous", "ambiguous_currency"}
                else "currency unknown"
            )
            return f"{amounts}({label})"

        if status == "known":
            if low is None:
                low = positive_amount(record.get("estimated_amount"))
            currency = str(
                compensation.get("currency") or record.get("currency") or ""
            ).strip().upper()
            if low is None:
                return "Unknown / not disclosed"
            amounts = f"{low:g}"
            if high is not None and high != low:
                amounts += f"–{high:g}"
            return (
                f"{amounts} {currency}"
                if currency
                else f"{amounts} (currency not verified)"
            )

        # Preserve positive amounts in older records without compensation metadata.
        legacy_amount = positive_amount(record.get("estimated_amount"))
        if legacy_amount is None:
            return "Unknown / not disclosed"

        currency = str(record.get("currency") or "").strip().upper()
        return (
            f"{legacy_amount:g} {currency}"
            if currency
            else f"{legacy_amount:g} (currency not verified)"
        )

    def show_work_candidates(self):
        """Display saved WorkHunter candidates without approving them."""
        candidates = getattr(self.work_hunter, "candidates", [])
        print("\n===== SAVED WORK CANDIDATES =====")
        print("Saved candidates:", len(candidates))

        if not candidates:
            print("No saved work candidates were found.")
            return

        for candidate in candidates[-20:]:
            if not isinstance(candidate, dict):
                continue

            print("\n----------------------------------------")
            print("ID:", candidate.get("candidate_id", "unknown"))
            print("Title:", candidate.get("title", "Untitled"))
            print("Source:", candidate.get("source", "unknown"))
            print("URL:", candidate.get("url", ""))
            print("Status:", candidate.get("status", "unknown"))
            print("Next action:", candidate.get("next_action", "hold"))
            print("Compensation:", self._format_work_compensation(candidate))

            metadata = candidate.get("metadata")
            if not isinstance(metadata, dict):
                metadata = {}

            source_url = metadata.get("source_url")
            if source_url:
                print("Source site:", source_url)

            geographic_eligibility = metadata.get(
                "geographic_eligibility", "unknown"
            )
            if geographic_eligibility not in (
                "eligible", "ineligible", "unknown"
            ):
                geographic_eligibility = "unknown"
            print("Geographic eligibility:", geographic_eligibility)

            qualification = candidate.get("qualification")
            if not isinstance(qualification, dict):
                qualification = {}

            legitimacy = candidate.get("legitimacy_assessment")
            if not isinstance(legitimacy, dict):
                legitimacy = {}

            print(
                "Qualification:",
                "qualified"
                if qualification.get("qualified") is True
                else "not qualified or unknown",
            )
            print(
                "Legitimacy:",
                legitimacy.get("status", "unknown"),
            )
            print(
                "Risk level:",
                legitimacy.get("risk_level", "unknown"),
            )
            print(
                "Investigation status:",
                candidate.get("investigation_status") or "unknown",
            )
            print(
                "Investigation confidence:",
                candidate.get("investigation_confidence") or "unknown",
            )

            for reason in legitimacy.get("reasons", []):
                if isinstance(reason, str) and reason.strip():
                    print("Legitimacy reason:", reason)

            unknown_requirements = candidate.get(
                "unknown_requirements", []
            )
            if isinstance(unknown_requirements, list):
                for requirement in unknown_requirements:
                    if isinstance(requirement, str) and requirement.strip():
                        print("Unresolved requirement:", requirement)

            print(
                "Reminder: assessment results do not guarantee a genuine "
                "job or payment."
            )

        print(
            "\nThese are saved candidates, not proof of genuine, "
            "open, or payable jobs. Review and approval are still required."
        )

    def show_qualified_work_opportunities(self):
        """Review saved, explicitly qualified work candidates without mutation."""
        candidates = getattr(
            getattr(self, "work_hunter", None),
            "candidates",
            [],
        )
        if not isinstance(candidates, list):
            candidates = []

        qualified = []
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue

            qualification = candidate.get("qualification")
            if not isinstance(qualification, dict):
                metadata = candidate.get("metadata")
                if not isinstance(metadata, dict):
                    metadata = {}
                qualification = metadata.get("qualification")

            if (
                isinstance(qualification, dict)
                and qualification.get("qualified") is True
            ):
                qualified.append((candidate, qualification))

        print("\n===== QUALIFIED WORK OPPORTUNITIES =====")
        print("Saved candidates:", len(candidates))
        print("Qualified candidates:", len(qualified))

        if not qualified:
            print("No explicitly qualified saved candidates were found.")
            print(
                "Unqualified or unknown candidates are not shown as qualified."
            )
            print("No candidate was changed, approved, or executed.")
            return

        for candidate, qualification in qualified[-20:]:
            print("\n----------------------------------------")
            print("Candidate ID:", candidate.get("candidate_id", "unknown"))
            print("Title:", candidate.get("title", "Untitled"))
            print("Source:", candidate.get("source", "unknown"))
            print("URL:", candidate.get("url", ""))
            metadata = candidate.get("metadata")
            if isinstance(metadata, dict) and metadata.get("source_url"):
                print("Source site:", metadata["source_url"])
            print("Compensation:", self._format_work_compensation(candidate))
            print("Qualification: qualified")
            if qualification.get("reason"):
                print("Qualification reason:", qualification["reason"])

            certificate_requirement = qualification.get(
                "certificate_requirement"
            )
            if not isinstance(certificate_requirement, dict):
                certificate_requirement = {}

            print(
                "Certificate requirement:",
                certificate_requirement.get("status", "unknown"),
            )
            print(
                "Certificate evidence basis:",
                certificate_requirement.get("basis", "not recorded"),
            )

            certificate_evidence = certificate_requirement.get(
                "evidence", []
            )
            if isinstance(certificate_evidence, list):
                for item in certificate_evidence:
                    if isinstance(item, str) and item.strip():
                        print("Certificate evidence:", item)

            legitimacy = candidate.get("legitimacy_assessment")
            if not isinstance(legitimacy, dict):
                legitimacy = {}
            print("Legitimacy:", legitimacy.get("status", "unknown"))
            print("Risk level:", legitimacy.get("risk_level", "unknown"))
            for reason in legitimacy.get("reasons", []):
                if isinstance(reason, str) and reason.strip():
                    print("Legitimacy reason:", reason)

            evidence = candidate.get("evidence_assessment")
            if not isinstance(evidence, dict):
                evidence = {}
            print("Evidence assessment:", evidence.get("status", "unknown"))

            service_match = candidate.get("service_match")
            if not isinstance(service_match, dict):
                service_match = {}
            match_value = service_match.get("match", "unknown")
            print("Capability match:", match_value)
            if service_match.get("service"):
                print("Matched service:", service_match["service"])
            if service_match.get("capability"):
                print("Matched capability:", service_match["capability"])
            for field, label in (
                ("matched_skills", "Matched skills"),
                ("missing_skills", "Missing skills"),
            ):
                values = service_match.get(field)
                if isinstance(values, list):
                    print(
                        label + ":",
                        ", ".join(str(value) for value in values)
                        or "none recorded",
                    )

            print(
                "Investigation status:",
                candidate.get("investigation_status") or "unknown",
            )
            print(
                "Investigation confidence:",
                candidate.get("investigation_confidence") or "unknown",
            )
            print("Next action:", candidate.get("next_action", "hold"))

            unknowns = candidate.get("unknown_requirements", [])
            if isinstance(unknowns, list):
                for unknown in unknowns:
                    if isinstance(unknown, str) and unknown.strip():
                        print("Unresolved requirement:", unknown)

        print(
            "\nReview only: qualification does not prove a genuine job, "
            "confirmed payment, or authorization to proceed."
        )
        print(
            "No candidate was changed, approved, promoted, accepted, or executed."
        )

    def renew_work_candidate_approval(self):
        """Request renewal of one explicitly selected expired approval."""
        candidates = getattr(self.work_hunter, "candidates", [])
        candidate_id = input("Candidate ID to renew: ").strip()

        if not candidate_id:
            print("Cancelled: no candidate ID supplied.")
            return

        candidate = next(
            (
                item
                for item in candidates
                if isinstance(item, dict)
                and item.get("candidate_id") == candidate_id
            ),
            None,
        )
        if candidate is None:
            print("Candidate not found. No approval request was created.")
            return

        metadata = candidate.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}
        previous = metadata.get("promotion_approval")
        if not isinstance(previous, dict):
            previous = {}

        print("\n===== CANDIDATE APPROVAL RENEWAL =====")
        print("Candidate ID:", candidate_id)
        print("Title:", candidate.get("title", "Untitled"))
        print("Next action:", candidate.get("next_action", "hold"))
        print(
            "Previous approval ID:",
            previous.get("approval_id", "not recorded"),
        )
        print(
            "This requests a fresh approval only if the previous request "
            "is expired and passes the existing safety checks."
        )
        print("It does not approve, accept, or execute the work.")

        confirmation = input(
            'Type RENEW to continue, or anything else to cancel: '
        ).strip()
        if confirmation != "RENEW":
            print("Cancelled. No renewal was requested.")
            return

        try:
            result = self.work_hunter.renew_expired_candidate_promotion(
                candidate_id
            )
        except Exception as exc:
            print("Renewal failed safely:", exc)
            return

        if not isinstance(result, dict):
            print("Renewal could not proceed. No approval was created.")
            return

        print("Renewal status:", result.get("status", "unknown"))
        if result.get("reason"):
            print("Reason:", result["reason"])
        if result.get("approval_id"):
            print("Approval ID:", result["approval_id"])

        if result.get("status") == "approval_required":
            if result.get("notified"):
                print("A new approval request was sent for notification.")
            elif result.get("token"):
                print(
                    "WARNING: Notification was not sent. "
                    "The one-time approval token is shown below; "
                    "keep it private."
                )
                print("Approval token:", result["token"])
            else:
                print(
                    "WARNING: No notification was confirmed. "
                    "Check approval delivery before taking further action."
                )

    def discover_live_work_leads(self):
        """Search for public work leads and investigate accepted results."""
        policy = getattr(self, "work_discovery_policy", None)
        if policy is None:
            print(
                "\nWork discovery is not ready: "
                "the capability-based discovery policy is not connected."
            )
            print("No search was started.")
            return None

        try:
            queries = policy.available_queries()
        except Exception as exc:
            print("Could not load supported work searches:", str(exc))
            print("No search was started.")
            return None

        if not queries:
            print(
                "\nNo supported production work services are available."
            )
            print("Register and verify a work service before discovery.")
            print("No search was started.")
            return None

        if self.configuration.get("freelancer_enabled", False):
            provider_name = "freelancer"
        elif self.configuration.get("searxng_enabled", False):
            provider_name = "searxng"
        elif self.configuration.get("himalayas_enabled", True):
            provider_name = "himalayas"
        else:
            provider_name = "arbeitnow"

        print(
            "\nSearching and investigating potential paid-work leads "
            f"using {provider_name}..."
        )
        try:
            run = self.work_opportunity_discovery_coordinator.discover_many(
                queries,
                provider=provider_name,
                max_results=5,
            )
        except Exception as exc:
            print("Discovery or investigation failed:", str(exc))
            print("No application or job acceptance was attempted.")
            return

        print("\nDiscovery status:", run.get("status", "unknown"))
        print("Search results examined:", run.get("searched_count", 0))
        print("Accepted for investigation:", run.get("accepted_count", 0))
        print("Rejected by discovery:", run.get("rejected_count", 0))
        print("Investigations returned:", run.get("investigated_count", 0))
        print("Investigation failures:", run.get("failure_count", 0))

        investigations = run.get("investigations", [])
        qualified_count = 0
        unqualified_count = 0
        unresolved_count = 0

        for item in investigations:
            if not isinstance(item, dict):
                unresolved_count += 1
                continue

            qualification = item.get("qualification")
            candidate = item.get("candidate")

            if not isinstance(qualification, dict) and isinstance(candidate, dict):
                metadata = candidate.get("metadata")
                if isinstance(metadata, dict):
                    qualification = metadata.get("qualification")

            if not isinstance(qualification, dict):
                unresolved_count += 1
                continue

            qualified = qualification.get("qualified")
            if qualified is True:
                qualified_count += 1
            elif qualified is False:
                unqualified_count += 1
            else:
                unresolved_count += 1

        print("Explicitly qualified:", qualified_count)
        print("Explicitly unqualified:", unqualified_count)
        print("Qualification unresolved:", unresolved_count)

        geography_counts = {
            "eligible": 0,
            "ineligible": 0,
            "unknown": 0,
        }
        compensation_counts = {
            "known": 0,
            "unknown_currency": 0,
            "unknown": 0,
        }

        for item in investigations:
            if not isinstance(item, dict):
                geography_counts["unknown"] += 1
                compensation_counts["unknown"] += 1
                continue

            candidate = item.get("candidate")
            metadata = (
                candidate.get("metadata")
                if isinstance(candidate, dict)
                else item.get("metadata")
            )
            if not isinstance(metadata, dict):
                metadata = {}

            geography = metadata.get("geographic_eligibility", "unknown")
            if geography not in geography_counts:
                geography = "unknown"
            geography_counts[geography] += 1

            compensation = metadata.get("compensation")
            status = (
                compensation.get("status", "unknown")
                if isinstance(compensation, dict)
                else "unknown"
            )
            if status not in compensation_counts:
                status = "unknown"
            compensation_counts[status] += 1

        for status, count in geography_counts.items():
            print(f"Geographic eligibility — {status}: {count}")

        for status, count in compensation_counts.items():
            print(f"Compensation status — {status}: {count}")

        legitimacy_counts = {
            "trusted": 0,
            "review": 0,
            "blocked": 0,
            "unknown": 0,
        }
        risk_counts = {
            "low": 0,
            "medium": 0,
            "high": 0,
            "unknown": 0,
        }
        evidence_counts = {
            "supported": 0,
            "partially_supported": 0,
            "insufficient": 0,
            "unknown": 0,
        }
        confidence_counts = {
            "HIGH": 0,
            "MEDIUM": 0,
            "LOW": 0,
            "unknown": 0,
        }
        unknown_requirements_counts = {
            "with unknowns": 0,
            "none recorded": 0,
        }

        for item in investigations:
            candidate = (
                item.get("candidate")
                if isinstance(item, dict)
                else None
            )
            if not isinstance(candidate, dict):
                candidate = item if isinstance(item, dict) else {}

            legitimacy = candidate.get("legitimacy_assessment")
            if not isinstance(legitimacy, dict):
                legitimacy = {}

            legitimacy_status = str(
                legitimacy.get("status", "unknown")
            ).strip().lower()
            if legitimacy_status not in legitimacy_counts:
                legitimacy_status = "unknown"
            legitimacy_counts[legitimacy_status] += 1

            risk_level = str(
                legitimacy.get("risk_level", "unknown")
            ).strip().lower()
            if risk_level not in risk_counts:
                risk_level = "unknown"
            risk_counts[risk_level] += 1

            evidence = candidate.get("evidence_assessment")
            if not isinstance(evidence, dict):
                evidence = {}

            evidence_status = str(
                evidence.get("status", "unknown")
            ).strip().lower()
            if evidence_status == "partial":
                evidence_status = "partially_supported"
            if evidence_status not in evidence_counts:
                evidence_status = "unknown"
            evidence_counts[evidence_status] += 1

            confidence = candidate.get("investigation_confidence")
            if isinstance(confidence, str) and confidence.strip():
                confidence_status = confidence.strip().upper()
                if confidence_status.lower() == "unknown":
                    confidence_status = "unknown"
            else:
                confidence_status = "unknown"

            if confidence_status not in confidence_counts:
                confidence_status = "unknown"
            confidence_counts[confidence_status] += 1

            unknown_requirements = candidate.get("unknown_requirements")
            has_unknowns = (
                isinstance(unknown_requirements, (list, tuple))
                and any(
                    isinstance(requirement, str) and requirement.strip()
                    for requirement in unknown_requirements
                )
            )
            label = "with unknowns" if has_unknowns else "none recorded"
            unknown_requirements_counts[label] += 1

        for status, count in legitimacy_counts.items():
            print(f"Legitimacy — {status}: {count}")

        for status, count in risk_counts.items():
            print(f"Risk level — {status}: {count}")

        for status, count in evidence_counts.items():
            print(f"Evidence assessment — {status}: {count}")

        for status, count in confidence_counts.items():
            print(f"Investigation confidence — {status}: {count}")

        for status, count in unknown_requirements_counts.items():
            print(f"Unknown requirements — {status}: {count}")

        for number, item in enumerate(run.get("investigations", []), start=1):
            print(f"\nInvestigation {number}:")
            if isinstance(item, dict):
                for key in (
                    "status", "title", "url", "lane", "category",
                    "reason", "error", "investigation_status",
                ):
                    value = item.get(key)
                    if value not in (None, "", [], {}):
                        print(f"   {key}: {str(value)[:500]}")
                print("   Result details:", str(item)[:1400])
            else:
                print("   Result:", str(item)[:1400])

        for failure in run.get("failures", []):
            print("\nInvestigation failure:", str(failure)[:1000])

        print(
            "\nSafety: investigations are not proof that a job is genuine, "
            "open, or payable. No applications were submitted and no jobs "
            "were accepted automatically."
        )
        return run

    def discover_gallery_images(self):
        """List shared-storage images using read-only discovery."""
        service = self.registry.get("gallery_discovery")
        report = service.discover()

        print("\n===== PHONE GALLERY IMAGE DISCOVERY =====")
        print("Mode:", report["mode"])
        print("Status:", report["status"])
        print("Images found:", len(report["images"]))
        print("Folders scanned:", len(report["scanned_directories"]))

        for index, item in enumerate(report["images"], start=1):
            size_kb = item["size_bytes"] / 1024
            print(f"\n[{index}] {item['name']} ({size_kb:.1f} KB)")
            print("Path:", item["path"])

        if report["truncated"]:
            print("\nResult limit reached; more images may exist.")

        for error in report["errors"]:
            print("Warning:", error)

    def select_gallery_images(self):
        """Save selected Gallery image paths for LifeStory without copying files."""
        service = self.registry.get("gallery_discovery")
        report = service.discover()

        print("\\n===== SELECT PHOTOS FOR LIFESTORY =====")

        if not report["available"] or not report["images"]:
            print("No accessible Gallery images were found.")
            return

        for index, item in enumerate(report["images"], start=1):
            size_kb = item["size_bytes"] / 1024
            print(f"[{index}] {item['name']} ({size_kb:.1f} KB)")

        raw_selection = input(
            "\\nEnter photo numbers separated by commas, or Q to cancel: "
        ).strip()

        if not raw_selection or raw_selection.lower() in {"q", "quit"}:
            print("Photo selection cancelled.")
            return

        try:
            numbers = [
                int(value.strip())
                for value in raw_selection.split(",")
            ]
        except ValueError:
            print("Invalid selection. Enter numbers separated by commas.")
            return

        if (
            not numbers
            or len(numbers) != len(set(numbers))
            or any(number < 1 or number > len(report["images"]) for number in numbers)
        ):
            print("Selection contains duplicate or invalid photo numbers.")
            return

        selected = [
            report["images"][number - 1]
            for number in numbers
        ]

        manifest = {
            "version": 1,
            "mode": "SELECTION_ONLY",
            "originals_modified": False,
            "images": selected,
        }

        manifest_path = Path("data/lifestory_selected_photos.json")
        temporary_path = manifest_path.with_name(
            manifest_path.name + ".tmp"
        )

        try:
            manifest_path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary_path.replace(manifest_path)
        except OSError as error:
            if temporary_path.exists():
                temporary_path.unlink()
            print("Could not save the selection:", type(error).__name__)
            return

        print(f"\\nSelected {len(selected)} photo(s) for LifeStory.")
        print("Saved selection:", manifest_path)
        print("Original photos were not changed or copied.")

    def import_gallery_photos(self):
        """Import selected Gallery photos after a separate confirmation."""
        manifest_path = Path("data/lifestory_selected_photos.json")

        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            print("No valid saved photo selection was found.")
            return

        images = manifest.get("images", []) if isinstance(manifest, dict) else []
        if not images:
            print("No photos are selected for LifeStory.")
            return

        print("\\n===== IMPORT PHOTOS INTO LIFESTORY =====")
        for image in images:
            if isinstance(image, dict):
                print("-", image.get("name", Path(image.get("path", "")).name))

        print(f"Selected photos: {len(images)}")
        print("Import mode: COPY ONLY")
        print("Original Gallery photos will not be changed.")

        confirmation = input(
            "Type YES to copy these photos into LifeStory: "
        ).strip()

        if confirmation != "YES":
            print("Photo import cancelled.")
            return

        service = self.registry.get("lifestory_photo_import")
        result = service.import_selected_photos(
            manifest_path=manifest_path,
            confirmed=True,
        )

        if not result.get("ok"):
            print("Photo import failed:", result.get("error", "Unknown error"))
            return

        details = result.get("result", {})
        imported = details.get("imported", [])
        skipped = details.get("skipped", [])

        print(f"\\nImported: {len(imported)}")
        print(f"Skipped: {len(skipped)}")
        print("Original Gallery photos were not modified.")

    def show_opportunities(self):

        opportunities = (
            self.opportunity_intelligence.list_opportunities()
        )

        print("\n===== XYFUSS OPPORTUNITIES =====")

        if not opportunities:
            print("No opportunities discovered.")
            return

        for opportunity in opportunities:
            print(
                f"\n[{opportunity.get('status', 'unknown').upper()}] "
                f"{opportunity.get('opportunity_id', '')}"
            )
            print(
                "Title:",
                opportunity.get("title", "")
            )
            print(
                "Source:",
                opportunity.get("source", "")
            )
            print("Compensation:", self._format_work_compensation(opportunity))

    def show_work_results(self):
        """Review recorded execution evidence without changing work state."""
        evidence_engine = getattr(self, "evidence_engine", None)
        intelligence = getattr(self, "opportunity_intelligence", None)

        print("\n===== RECORDED WORK RESULTS =====")

        if evidence_engine is None or intelligence is None:
            print("Work-result review is unavailable: required components are missing.")
            return

        try:
            records = evidence_engine.get_records()
            opportunities = intelligence.list_opportunities()
        except Exception as error:
            print("Unable to read saved work results:", type(error).__name__)
            return

        if not isinstance(records, list):
            print("Saved evidence is unavailable in the expected format.")
            return

        if not isinstance(opportunities, list):
            opportunities = []

        opportunity_by_id = {}
        for opportunity in opportunities:
            if not isinstance(opportunity, dict):
                continue
            opportunity_id = (
                opportunity.get("opportunity_id")
                or opportunity.get("id")
            )
            if opportunity_id is not None:
                opportunity_by_id[str(opportunity_id)] = opportunity

        results = []
        for record in records:
            if not isinstance(record, dict):
                continue

            classification = record.get("classification")
            if not classification:
                classification = record.get("evidence_type")
            if hasattr(classification, "value"):
                classification = classification.value

            if str(classification or "").lower() != "result":
                continue

            opportunity_id = record.get("related_decision")
            if opportunity_id is None or not str(opportunity_id).strip():
                continue

            results.append((record, str(opportunity_id)))

        print("Saved execution-result records:", len(results))

        if not results:
            print("No saved execution-result evidence was found.")
        else:
            for record, opportunity_id in results[-20:]:
                opportunity = opportunity_by_id.get(opportunity_id, {})

                print("\n----------------------------------------")
                print("Opportunity ID:", opportunity_id)
                print(
                    "Opportunity title:",
                    opportunity.get("title", "Not available in saved opportunities"),
                )
                print(
                    "Opportunity status:",
                    opportunity.get("status", "unknown"),
                )
                print("Evidence source:", record.get("source", "unknown"))
                print("Evidence timestamp:", record.get("timestamp", "unknown"))
                print(
                    "Recorded execution evidence verification:",
                    record.get("verification", "unknown"),
                )

                observation = record.get("observation")
                if observation is None:
                    observation = record.get("description", "")
                summary = str(observation or "").replace("\\n", " ")
                if len(summary) > 500:
                    summary = summary[:497] + "..."
                print("Recorded execution details:", summary or "Not available")

        print(
            "\nThis is a read-only review of saved evidence. "
            "Delivery verification was not rerun. "
            "Recorded execution verification does not, by itself, prove "
            "that deliverables were independently verified or accepted."
        )

    def show_work_delivery_status(self):
        """Review recorded delivery verification without changing state."""
        evidence_engine = getattr(self, "evidence_engine", None)
        intelligence = getattr(self, "opportunity_intelligence", None)

        print("\\n===== RECORDED DELIVERY STATUS =====")

        if evidence_engine is None or intelligence is None:
            print("Delivery-status review is unavailable: components are missing.")
            return

        try:
            records = evidence_engine.get_records()
            opportunities = intelligence.list_opportunities()
        except Exception as error:
            print("Unable to read delivery status:", type(error).__name__)
            return

        if not isinstance(records, list):
            print("Saved evidence is unavailable in the expected format.")
            return

        if not isinstance(opportunities, list):
            print("Saved opportunities are unavailable in the expected format.")
            return

        verified_by_opportunity = {}

        for record in records:
            if not isinstance(record, dict):
                continue

            classification = record.get("classification")
            if not classification:
                classification = record.get("evidence_type")
            if hasattr(classification, "value"):
                classification = classification.value

            if str(classification or "").lower() != "result":
                continue

            related_id = record.get("related_decision")
            if related_id is None:
                continue

            observation = record.get("observation")
            if observation is None:
                observation = record.get("description")

            if isinstance(observation, str):
                try:
                    observation = ast.literal_eval(observation)
                except (ValueError, SyntaxError):
                    continue

            if not isinstance(observation, dict):
                continue

            opportunity_id = str(related_id)
            if str(observation.get("opportunity_id", "")) != opportunity_id:
                continue
            if observation.get("verified") is not True:
                continue
            if not isinstance(observation.get("service"), str):
                continue
            if not observation.get("service").strip():
                continue

            deliverables = observation.get("deliverables")
            checks = observation.get("verification")

            if not isinstance(deliverables, dict) or not deliverables:
                continue
            if not isinstance(checks, dict) or not checks:
                continue
            if any(value is not True for value in checks.values()):
                continue

            verified_by_opportunity[opportunity_id] = observation

        print("Saved delivery-verification records are reviewed below.")

        if not opportunities:
            print("No saved opportunities were found.")
            return

        for opportunity in opportunities:
            if not isinstance(opportunity, dict):
                continue

            opportunity_id = (
                opportunity.get("opportunity_id") or opportunity.get("id")
            )
            if opportunity_id is None:
                continue

            key = str(opportunity_id)
            print("\\n----------------------------------------")
            print("Opportunity ID:", key)
            print("Title:", opportunity.get("title", "Unknown"))
            print("Opportunity status:", opportunity.get("status", "unknown"))

            verification = verified_by_opportunity.get(key)
            if verification is None:
                print("Delivery status: NOT VERIFIED / UNKNOWN")
                print("Reason: No matching explicit successful delivery-verification record was found.")
                continue

            print("Delivery status: RECORDED AS VERIFIED")
            print("Service:", verification["service"])
            print("Verified deliverables:", ", ".join(verification["deliverables"]))
            print("Verification checks:", ", ".join(verification["verification"]))

        print(
            "\\nRead-only review: no work was executed, no evidence was created, "
            "and no opportunity status was changed. A saved record is not "
            "independent proof of client acceptance."
        )

    def show_opportunity_status(self):

        print(
            "\n===== XYFUSS OPPORTUNITY STATUS ====="
        )

        print("\nRegistered opportunities:")
        print(
            self.opportunity_intelligence.status()
        )

        work_hunter = getattr(
            self,
            "work_hunter",
            None,
        )
        if work_hunter is not None:
            status_method = getattr(
                work_hunter,
                "status",
                None,
            )
            if callable(status_method):
                print("\nSaved work candidates:")
                print(status_method())

    def show_owner_report(self):

        return self.owner_report.show()

    # -------------------------------------------------
    # BOOT
    # -------------------------------------------------

    def boot(self):

        print(
            "\n========== BOOT SEQUENCE =========="
        )

        print(
            "Running stability preflight..."
        )

        preflight = self.stability.preflight(
            self.registry
        )

        if not preflight.get(
            "passed",
            False
        ):

            print(
                "\n⚠ STABILITY PREFLIGHT FAILED"
            )

            self.stability.show()

            print(
                "\nKernel startup cancelled."
            )

            return False

        print(
            "✓ Stability preflight passed"
        )

        print(
            "\nLoading plugins..."
        )

        try:

            self.plugin_manager.load_plugins(
                self.command_center
            )

        except Exception as error:

            traceback_text = (
                traceback.format_exc()
            )

            report = self.stability.diagnose(
                "plugin_manager",
                error,
                {
                    "operation": "load_plugins"
                },
                traceback_text
            )

            self.failure_analyzer.show_report(
                report
            )

            print(
                "\n⚠ Plugin loading failed."
            )

            print(
                "Core services remain available."
            )

        print(
            "\nRegistering commands..."
        )

        self.command_center.help()

        recovery_point = (
            self.recovery.create_recovery_point(
                "successful_boot",
                update_last_known_good=False
            )
        )

        if recovery_point:

            self.stability.mark_known_good(
                self.registry,
                "Successful Xyfuss boot",
                recovery_point=recovery_point
            )

        print(
            "\nKernel online."
        )

        print(
            "System Ready."
        )

        return True

    # -------------------------------------------------
    # CUSTOMER INTELLIGENCE
    # -------------------------------------------------

    def show_customers(self):

        customers = (
            self.customer_intelligence.list_customers()
        )

        print("\n===== XYFUSS CUSTOMERS =====")

        if not customers:
            print("No customers registered.")
            return

        for customer in customers:

            relationship = customer.get(
                "relationship",
                {}
            )

            print(
                f"\n[{relationship.get('status', 'unknown').upper()}] "
                f"{customer.get('customer_id', '')}"
            )

            print(
                "Name:",
                customer.get("name", "")
            )

            print(
                "Company:",
                customer.get("company", "")
            )

            print(
                "Type:",
                relationship.get("type", "")
            )

            print(
                "Opportunities:",
                len(customer.get("opportunities", []))
            )

            print(
                "Tasks:",
                len(customer.get("tasks", []))
            )

            print(
                "Projects:",
                len(customer.get("projects", []))
            )

    def show_commerce_opportunities(self):
        """Show registered Xyfuss commerce opportunities."""

        commerce = self.commerce_opportunity

        if commerce is None:
            print("\n❌ Commerce Opportunity Engine is not available.")
            return False

        opportunities = commerce.list_opportunities()

        print("\n===== XYFUSS COMMERCE OPPORTUNITIES =====")

        if not opportunities:
            print("No commerce opportunities registered.")
            return []

        for opportunity in opportunities:
            print("\n-----------------------------------")
            print(
                f"ID: {opportunity.get('opportunity_id', '')}"
            )
            print(
                f"Title: {opportunity.get('title', '')}"
            )
            print(
                f"Type: {opportunity.get('type', '')}"
            )
            print(
                f"Source: {opportunity.get('source', '')}"
            )
            print(
                f"Status: {opportunity.get('status', '')}"
            )
            print(
                f"Destination: {opportunity.get('destination_url', '')}"
            )
            print(
                f"Referral: {opportunity.get('referral_url', '')}"
            )
            print(
                f"Commission rate: "
                f"{opportunity.get('commission_rate', 0)}%"
            )
            print(
                f"Commission amount: "
                f"{opportunity.get('commission_amount', 0)} "
                f"{opportunity.get('currency', 'ZAR')}"
            )
            print(
                f"Clicks: {opportunity.get('click_count', 0)}"
            )
            print(
                f"Conversions: {opportunity.get('conversion_count', 0)}"
            )

        return opportunities


    def show_commerce_status(self):
        """Show Xyfuss commerce opportunity status."""

        commerce = self.commerce_opportunity

        if commerce is None:
            print("\n❌ Commerce Opportunity Engine is not available.")
            return False

        status = commerce.status()

        print("\n===== XYFUSS COMMERCE STATUS =====")

        for key, value in status.items():
            print(f"{key}: {value}")

        return status


    def show_customer_status(self):

        print(
            "\n===== XYFUSS CUSTOMER INTELLIGENCE STATUS ====="
        )

        print(
            self.customer_intelligence.status()
        )

    # -------------------------------------------------
    # SCHEDULER
    # -------------------------------------------------

    def show_scheduler(self):
        """Show registered Xyfuss scheduled jobs."""
        return self.scheduler.list_jobs()

    def run_scheduler_all(self):
        """Run all currently registered scheduler jobs."""
        return self.scheduler.run_all()

    # -------------------------------------------------
    # STATUS
    # -------------------------------------------------

    def status(self):

        print(
            "\n========== KERNEL STATUS =========="
        )

        services = [
            "Kernel",
            "Service Registry",
            "Event Bus",
            "Memory",
            "Guardian",
            "Project Tracker",
            "Backup Manager",
            "Audit Log",
            "Event History",
            "Notification Service",
            "Scheduler",
            "Command Center",
            "Plugin Manager",
            "Intelligence Engine",
            "Feature Validator",
            "Feature Manager",
            "Integrity Checker",
            "Impact Engine",
            "Revenue Tracker",
            "Capability Registry",
            "Failure Analyzer",
            "Stability Manager",
            "Recovery Manager",
            "Maintenance Monitor",
            "Maintenance Engine",
            "Data Profiler",
            "Data Cleaner",
            "Data Validator",
            "Data Reconciler",
            "Data Anomaly Detector",
        ]

        for service in services:

            print(
                f"{service:<25}: Online"
            )

        grid_status = self.global_grid.status()
        print(
            f"{'Global Grid':<25}: Registered "
            f"(dispatch={'enabled' if grid_status['dispatch_enabled'] else 'disabled'}, "
            f"audit_pending={grid_status['audit_outbox_pending']})"
        )

    # -------------------------------------------------
    # SERVICES / INTELLIGENCE
    # -------------------------------------------------

    def services(self):

        self.registry.list_services()

    def analyze(self):

        return self.intelligence.analyze()

    def show_events(self):

        self.event_history.show()

    def show_audit(self):

        self.audit_log.show_logs()

    def show_notifications(self):

        self.notifications.show_notifications()

    def list_features(self):

        self.feature_manager.list_features()

    # -------------------------------------------------
    # SERVICE ACCESS
    # -------------------------------------------------

    def get_service(
        self,
        name
    ):

        return self.registry.get(
            name
        )

    def exists(
        self,
        name
    ):

        return self.registry.exists(
            name
        )


    # -------------------------------------------------
    # XYFUSS SYSTEM HANDLER ENTRY POINTS
    # -------------------------------------------------

    def handle_memory_storage(self, key, value):
        """Store a key/value item through the existing persistent Memory API."""
        return self.memory.remember(key, value)

    def handle_memory_retrieval(self, key):
        """Retrieve an item through the existing persistent Memory API."""
        return self.memory.recall(key)

    def handle_web_search(self, query, **kwargs):
        """Use the configured SearXNG provider; disabled/unavailable states remain explicit."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string.")
        provider = getattr(self, "searxng_search_provider", None)
        if provider is None:
            return {"status": "unavailable", "query": query, "results": [], "limitations": ["No SearXNG provider is configured."]}
        status = provider.status() if hasattr(provider, "status") else {}
        if isinstance(status, dict) and status.get("enabled") is False:
            return {"status": "disabled", "query": query, "results": [], "limitations": ["SearXNG is disabled in the current configuration."]}
        return provider.search(query, **kwargs)

    def handle_data_collection(self, url):
        """Collect a public URL using the existing SSRF-protected GlobalCollector."""
        return self.global_collector.collect_url(url)

    def handle_source_validation(self, observation, content):
        """Validate collected content against its observation using GlobalCollector."""
        return self.global_collector.validate_content(observation, content)

    def handle_security_check(self, target):
        """Perform a conservative input safety review without granting access or approval."""
        value = str(target or "").strip()
        if not value:
            raise ValueError("target is required.")
        return {
            "target_supplied": True,
            "review_status": "manual_review_required",
            "automatic_permission_granted": False,
            "recommendation": "Verify identity, destination, requested permissions, and potential side effects before proceeding.",
        }

    def handle_user_approval(self, action, scope, reason="", risk="", opportunity_id="", metadata=None):
        """Create a scoped approval request; this does not approve the action."""
        return self.approval_service.create_request(
            action=action,
            scope=scope,
            reason=reason,
            risk=risk,
            opportunity_id=opportunity_id,
            metadata=metadata,
        )

    def handle_payment_tracking(self, transaction_id, source, amount, currency="ZAR", **kwargs):
        """Record a payment through RevenueTracker; verification remains explicit."""
        return self.revenue_tracker.record_payment(
            transaction_id=transaction_id,
            source=source,
            amount=amount,
            currency=currency,
            **kwargs,
        )

    def handle_opportunity_tracking(self, action="list", opportunity_id=None, **kwargs):
        """Register, update, find, or list opportunities through OpportunityIntelligence."""
        action = str(action or "list").strip().lower()
        if action == "register":
            return self.opportunity_intelligence.register(**kwargs)
        if action == "update_status":
            if not opportunity_id:
                raise ValueError("opportunity_id is required for update_status.")
            return self.opportunity_intelligence.update_status(opportunity_id, kwargs.get("status"))
        if action == "find":
            return self.opportunity_intelligence.find_opportunities(**kwargs)
        if action == "list":
            return self.opportunity_intelligence.list_opportunities()
        raise ValueError("action must be register, update_status, find, or list.")

    def handle_audit_logging(self, event, category="system", data=None):
        """Write an event through the existing persistent AuditLog."""
        return self.audit_log.record(event, category=category, data=data)

    def handle_global_grid_audit_sync(self, limit=100):
        """Replay pending Global Grid audit events into the kernel AuditLog."""
        return self.global_grid.flush_audit_outbox(limit=limit)
