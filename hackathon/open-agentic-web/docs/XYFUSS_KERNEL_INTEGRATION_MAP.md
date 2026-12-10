# XYFUSS Kernel Integration Map

**Status:** Repository inspection record — architecture branch  
**Inspected source:** `core/kernel.py`, `core/intelligence_orchestrator.py`, `core/evidence_engine.py`, and connected service implementations.  
**Purpose:** Record the actual construction and connection points for the next integration stage. This is not a claim that the proposed Central Intelligence layer is implemented.

## 1. Composition root

`XyfussKernel` is the composition root. It creates a `ServiceRegistry`, constructs shared infrastructure and domain services, registers them, then wires cross-service references. New orchestration should be added here only after its interfaces and lifecycle are defined.

Shared infrastructure already constructed includes:
- ServiceRegistry
- EventBus
- Memory
- AuditLog and EventHistory
- AuthenticationService and Guardian
- ApprovalService
- NotificationService
- Scheduler
- CommandCenter
- Configuration and runtime controls

These should remain the authoritative shared instances. Avoid constructing duplicate Memory, EvidenceEngine, ApprovalService, EventBus or execution engines.

## 2. Existing problem-solving path

The Kernel constructs `IntelligenceOrchestrator`. That orchestrator internally constructs:
- ProblemIntelligence
- RepositoryIntelligence
- SolutionMemory
- ProblemSolver
- ExecutionEngine
- RepairEngine
- EvidenceEvaluator
- EvidenceEngine

The Kernel then reuses the orchestrator's ExecutionEngine and RepairEngine and registers those same instances. Later, the Kernel constructs its shared EvidenceEngine and assigns that instance to `intelligence_orchestrator.evidence_engine`.

**Integration implication:** preserve this instance-reuse pattern. A future Central Intelligence coordinator should call the existing orchestrator and shared evidence service through registered references; it should not instantiate a second problem solver, execution engine or evidence store.

Current scope note: the inspected ProblemSolver describes software/project problem intake, investigation, verification, root-cause determination and repair planning. It is not yet a universal research or reasoning engine.

## 3. Existing opportunity path

The Kernel constructs and registers:
- WorkOpportunitySearchProvider interface and configured provider implementations
- SearXNGSearchProvider
- FreelancerSearchProvider
- ArbeitnowSearchProvider
- HimalayasSearchProvider
- WorkOpportunityURLDiscovery
- WorkOpportunityDiscovery
- WorkOpportunityDiscoveryCoordinator
- WorkRequirementInvestigator
- WorkHunter
- OpportunityIntelligence
- OpportunityLegitimacyAssessor

The coordinator receives the configured provider map, URL discovery and work discovery services.

The Kernel subsequently connects WorkHunter to the shared OpportunityIntelligence, GlobalCollector, EvidenceEngine and OpportunityLegitimacyAssessor.

**Integration implication:** use WorkOpportunityDiscoveryCoordinator as the existing search/discovery entry point and pass its results into existing qualification and opportunity services. Do not create another search coordinator.

Provider availability/configuration and live search success must be checked at runtime; registration alone does not prove that every provider is configured or reachable.

## 4. Existing mission, approval, execution and delivery path

The Kernel constructs:
- AutonomousWorkOrchestrator
- AutonomousWorkMissionRunner
- WorkExecutionCoordinator
- WorkLifecycleCoordinator
- WorkExecutionPolicy
- RuntimeAuthorization
- WorkDeliveryVerifier
- ClientRequirementVerifier
- ClientDeliveryService

AutonomousWorkMissionRunner receives the existing mission orchestrator, OpportunityIntelligence, ApprovalService and WorkLifecycleCoordinator.

WorkLifecycleCoordinator receives the existing OpportunityIntelligence, ApprovalService, WorkExecutionCoordinator, WorkDeliveryVerifier, ClientRequirementVerifier, WorkServiceRegistry, WorkExecutionPolicy, RuntimeAuthorization, Memory and ClientDeliveryService.

Bounty execution is explicitly blocked by WorkLifecycleCoordinator until dedicated program-scope verification and a bounty-specific executor are configured.

**Integration implication:** Central Intelligence should prepare and route a task to this lifecycle. It should not bypass mission state, approval, policy or runtime authorization. Client delivery remains conditional on configured consent and delivery policy.

## 5. Existing global discovery and learning path

The Kernel constructs and registers:
- GlobalSourceDiscovery
- GlobalSourceNetwork (with default source families)
- GlobalSourceAdapter
- GlobalCollector
- GlobalDiscoveryCoordinator
- GlobalDiscoveryProcessor
- GlobalKnowledgeExtractor
- EvidenceEvaluator
- GlobalKnowledgeEngine
- GlobalLearningPipeline

GlobalLearningPipeline receives the existing discovery, adapter, collector, extractor, evidence evaluator, knowledge engine, Memory, processor and coordinator.

The pipeline separates structural validation, insight extraction, evidence evaluation and verified knowledge persistence. Its storage gate checks that an evaluation marks the problem resolved and learnable; persistence into Memory requires the knowledge record to be marked verified.

**Integration implication:** central research should call this pipeline for source discovery and verified knowledge learning. It should preserve source provenance and must not treat collection as verification.

## 6. Existing finance and outcome path

The Kernel constructs:
- ImpactEngine
- RevenueTracker
- PaymentProfile
- OrderStore
- PaymentGateway
- OwnerReport

RevenueTracker is connected to ImpactEngine, EventBus and AuditLog. PaymentGateway is connected to PaymentProfile, RevenueTracker, notifications, AuditLog, EventBus and OrderStore.

The inspected Stripe webhook path verifies the provider signature, payment status, XYFUSS order, amount and currency before confirming payment and recording revenue. RevenueTracker rejects records without a positive amount, transaction ID, source, verification and unique transaction ID. It distinguishes real, test and simulation records.

**Integration implication:** an opportunity being completed or delivered must not automatically be marked paid. Use the provider-verified payment state and preserve test/simulation distinctions. The current inspected provider implementation is Stripe-specific.

## 7. Proposed Central Intelligence insertion point

No new coordinator is added by this inspection. The intended future integration shape is:

```text
User / Runtime Request
        |
        v
Central Intelligence Coordinator  [PROPOSED]
        |
        +--> WorkOpportunityDiscoveryCoordinator
        |        |
        |        +--> WorkHunter / OpportunityIntelligence
        |
        +--> GlobalLearningPipeline
        |        |
        |        +--> GlobalCollector / Evidence / Memory
        |
        +--> IntelligenceOrchestrator
        |        |
        |        +--> ProblemIntelligence / ProblemSolver
        |
        +--> Best Answer / Research Proposal capabilities [PROPOSED]
        |
        +--> ApprovalService / Guardian / Policies
                 |
                 v
          WorkLifecycleCoordinator
                 |
          Execution / Delivery verification
                 |
          PaymentGateway / RevenueTracker
                 |
          ImpactEngine / Memory / Learning
```

The coordinator should reference services already owned by the Kernel. It should create task-level orchestration state, not duplicate the underlying domain records or service registries.

## 8. Gaps to resolve before implementation

1. Define one task envelope with stable task ID, objective, context, constraints, expected output, risk, state and provenance.
2. Define a shared evidence reference contract so research, opportunity and software workflows can point to evidence without copying or losing provenance.
3. Define explicit transitions and idempotency across mission, opportunity, delivery and payment states.
4. Confirm how GlobalSourceDiscovery requests are populated and which registered source adapters are operational in the hackathon environment.
5. Confirm how the current WorkOpportunityDiscoveryCoordinator output becomes a WorkHunter/OpportunityIntelligence record and mission; test the real path.
6. Define the proposed Best Answer and Research Proposal output interfaces.
7. Define agent identity and structured communication. CapabilityRegistry alone is not an agent messaging layer.
8. Add integration tests before changing existing public interfaces.

## 9. Immediate next implementation step

Before adding the Central Intelligence class, add or identify tests that exercise the current connected path:
- provider result → URL discovery → opportunity qualification/registration
- qualified opportunity → mission preparation → approval request
- approved opportunity → bounded execution → delivery verification
- verified provider payment → revenue record
- evidence evaluation → verified knowledge → Memory persistence

Use test fixtures and simulated payment records where live external credentials are unavailable. Do not use real money or submit external applications during automated tests.

**Preservation rule:** inspect, reuse, test and extend existing services. Do not restart XYFUSS or replace working subsystems to fit this map.
