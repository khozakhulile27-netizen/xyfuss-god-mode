import unittest

from core.runtime_controller import RuntimeController


class FakeConfiguration:
    def __init__(
        self,
        enabled=True,
        searxng_enabled=False,
        freelancer_enabled=False,
        himalayas_enabled=False,
    ):
        self.settings = {
            "continuous_runtime_enabled": enabled,
            "runtime_cycle_interval_seconds": 300,
            "searxng_enabled": searxng_enabled,
            "freelancer_enabled": freelancer_enabled,
            "himalayas_enabled": himalayas_enabled,
        }

    def get(self, key):
        return self.settings.get(key)


class FakeMaintenanceMonitor:
    def inspect(self):
        return {
            "services": {"healthy": True},
            "stability": {"healthy": True},
            "data": {"healthy": True},
        }


class FakeRecoveryManager:
    def recovery_readiness(self):
        return {"ready": True}


class FakeDiscoveryCoordinator:
    def __init__(self, result=None):
        self.result = result or {"accepted": []}
        self.queries = []
        self.providers = []

    def discover(self, query, **kwargs):
        self.queries.append(query)
        self.providers.append(kwargs.get("provider"))
        return self.result


class FakeWorkDiscoveryPolicy:
    def __init__(self, result=None):
        self.result = result or {
            "status": "selected",
            "query": "legitimate remote Python software development freelance work",
            "query_index": 0,
            "query_count": 3,
        }
        self.selection_requests = []

    def select_query(self, index=0):
        self.selection_requests.append(index)

        result = dict(self.result)
        result["query_index"] = index
        return result


class FakeApprovalService:
    def __init__(self, active_ids=None, approved_ids=None):
        self.active_ids = set(active_ids or [])
        self.approved_ids = set(approved_ids or [])
        self.lookups = []
        self.approved_lookups = []

    def find_active(self, action, opportunity_id=""):
        self.lookups.append((action, opportunity_id))

        if (
            action == "promote_work_candidate"
            and opportunity_id in self.active_ids
        ):
            return {
                "approval_id": "approval_existing",
                "action": action,
                "opportunity_id": opportunity_id,
                "status": "awaiting_approval",
            }

        return None

    def find_approved(self, action, opportunity_id=""):
        self.approved_lookups.append((action, opportunity_id))

        if (
            action == "promote_work_candidate"
            and opportunity_id in self.approved_ids
        ):
            return {
                "approval_id": "approval_approved",
                "action": action,
                "opportunity_id": opportunity_id,
                "status": "approved",
                "approved": True,
            }

        return None


class FakeWorkHunter:
    def __init__(self, candidates):
        self.candidates = candidates
        self.promotion_requests = []
        self.registration_requests = []

    def request_candidate_promotion(self, candidate_id):
        self.promotion_requests.append(candidate_id)
        return {
            "status": "approval_required",
            "candidate_id": candidate_id,
            "approval_id": "approval_new",
            "notified": True,
        }

    def register_opportunity(self, candidate_id, approval_id=None):
        self.registration_requests.append(
            (candidate_id, approval_id)
        )
        return {
            "status": "discovered",
            "opportunity_id": "opp_authoritative_001",
            "metadata": {
                "work_hunter_lane": "coding",
            },
        }


class FakeAutonomousWorkMissionRunner:
    def __init__(self):
        self.investigation_requests = []
        self.prepare_requests = []
        self.approval_requests = []
        self.authorization_requests = []

    def authorize_mission(self, mission_id):
        self.authorization_requests.append(mission_id)
        return {
            "status": "authorized",
            "mission_id": mission_id,
            "mission": {
                "mission_id": mission_id,
                "state": "AUTHORIZED",
            },
        }

    def investigate(self, mission_id):
        self.investigation_requests.append(mission_id)
        mission = {
            "mission_id": mission_id,
            "state": "QUALIFIED",
        }
        return {
            "status": "qualified",
            "mission_id": mission_id,
            "mission": mission,
        }

    def prepare_mission(self, mission_id):
        self.prepare_requests.append(mission_id)
        return {
            "status": "prepared",
            "mission_id": mission_id,
            "mission": {
                "mission_id": mission_id,
                "state": "MISSION_PREPARED",
            },
        }

    def request_approval(self, mission_id):
        self.approval_requests.append(mission_id)
        return {
            "status": "approval_required",
            "mission_id": mission_id,
            "approval_id": "approval_mission_test_001",
            "mission": {
                "mission_id": mission_id,
                "state": "APPROVAL_PENDING",
            },
            "notified": True,
        }


class FakeAutonomousWorkOrchestrator:
    def __init__(self):
        self.mission_lookups = []
        self.mission_requests = []
        self.missions = {}

    def get_mission_by_opportunity(self, opportunity_id):
        self.mission_lookups.append(opportunity_id)
        for mission in self.missions.values():
            if mission.get("opportunity_id") == opportunity_id:
                return mission
        return None

    def get_mission(self, mission_id):
        return self.missions.get(mission_id)

    def create_mission(
        self,
        opportunity_id,
        lane,
        current_step="",
        next_action="investigate",
    ):
        self.mission_requests.append(
            {
                "opportunity_id": opportunity_id,
                "lane": lane,
                "current_step": current_step,
                "next_action": next_action,
            }
        )
        mission = {
            "mission_id": "mission_test_001",
            "opportunity_id": opportunity_id,
            "lane": lane,
            "state": "DISCOVERED",
        }
        self.missions[mission["mission_id"]] = mission
        return mission


def build_controller(
    candidates,
    active_ids=None,
    approved_ids=None,
    discovery_result=None,
    autonomous_work_orchestrator=None,
    autonomous_work_mission_runner=None,
    work_discovery_policy=None,
    searxng_enabled=False,
    freelancer_enabled=False,
    himalayas_enabled=False,
):
    discovery = FakeDiscoveryCoordinator(
        result=discovery_result or {"accepted": []}
    )
    hunter = FakeWorkHunter(candidates)
    approval = FakeApprovalService(
        active_ids=active_ids,
        approved_ids=approved_ids,
    )

    controller = RuntimeController(
        configuration=FakeConfiguration(
            searxng_enabled=searxng_enabled,
            freelancer_enabled=freelancer_enabled,
            himalayas_enabled=himalayas_enabled,
        ),
        maintenance_monitor=FakeMaintenanceMonitor(),
        recovery_manager=FakeRecoveryManager(),
        work_opportunity_discovery_coordinator=discovery,
        work_hunter=hunter,
        approval_service=approval,
        autonomous_work_orchestrator=autonomous_work_orchestrator,
        autonomous_work_mission_runner=autonomous_work_mission_runner,
        work_discovery_policy=work_discovery_policy,
    )

    return controller, discovery, hunter, approval


class TestRuntimeController(unittest.TestCase):
    def test_cycle_uses_arbeitnow_when_searxng_is_disabled(self):
        controller, discovery, _, _ = build_controller(
            [], searxng_enabled=False
        )
        result = controller.run_cycle("provider selection test")
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(discovery.providers, ['arbeitnow'])

    def test_cycle_uses_searxng_when_enabled(self):
        controller, discovery, _, _ = build_controller(
            [], searxng_enabled=True
        )
        result = controller.run_cycle("provider selection test")
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(discovery.providers, ['searxng'])

    def test_cycle_uses_freelancer_when_enabled(self):
        controller, discovery, _, _ = build_controller(
            [],
            freelancer_enabled=True,
        )
        result = controller.run_cycle("provider selection test")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(discovery.providers, ["freelancer"])

    def test_cycle_prefers_freelancer_when_both_providers_are_enabled(self):
        controller, discovery, _, _ = build_controller(
            [],
            searxng_enabled=True,
            freelancer_enabled=True,
        )
        result = controller.run_cycle("provider selection test")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(discovery.providers, ["freelancer"])

    def test_cycle_propagates_partial_discovery_status(self):
        controller, _, _, _ = build_controller(
            [],
            discovery_result={
                "status": "partial",
                "accepted_count": 2,
                "investigated_count": 1,
                "failure_count": 1,
            },
        )

        result = controller.run_cycle("partial discovery test")

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["discovery_status"], "partial")

    def test_cycle_does_not_report_failed_discovery_as_completed(self):
        controller, _, _, _ = build_controller(
            [],
            discovery_result={
                "status": "failed",
                "accepted_count": 1,
                "investigated_count": 0,
                "failure_count": 1,
            },
        )

        result = controller.run_cycle("failed discovery test")

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["discovery_status"], "failed")

    def test_cycle_uses_himalayas_when_no_authenticated_or_custom_provider_is_enabled(self):
        controller, discovery, _, _ = build_controller(
            [],
            himalayas_enabled=True,
        )
        result = controller.run_cycle("provider selection test")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(discovery.providers, ["himalayas"])

    def test_cycle_selects_query_from_discovery_policy(self):
        candidates = []
        policy = FakeWorkDiscoveryPolicy()

        controller, discovery, hunter, approval = build_controller(
            candidates,
            work_discovery_policy=policy,
        )

        result = controller.run_cycle()

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            discovery.queries,
            [
                "legitimate remote Python software development freelance work",
            ],
        )
        self.assertEqual(policy.selection_requests, [0])
        self.assertTrue(result["query"])


    def test_cycle_rotates_discovery_query_index(self):
        candidates = []

        queries = [
            "query-zero",
            "query-one",
            "query-two",
        ]

        policy = FakeWorkDiscoveryPolicy(
            {
                "status": "selected",
                "query": "query-zero",
                "query_index": 0,
                "query_count": 3,
            }
        )

        controller, discovery, hunter, approval = build_controller(
            candidates,
            work_discovery_policy=policy,
        )

        def select_query(index=0):
            policy.selection_requests.append(index)

            return {
                "status": "selected",
                "query": queries[index],
                "query_index": index,
                "query_count": len(queries),
            }

        policy.select_query = select_query

        results = [
            controller.run_cycle(),
            controller.run_cycle(),
            controller.run_cycle(),
            controller.run_cycle(),
        ]

        self.assertEqual(
            policy.selection_requests,
            [0, 1, 2, 0],
        )
        self.assertEqual(
            [result["query"] for result in results],
            [
                "query-zero",
                "query-one",
                "query-two",
                "query-zero",
            ],
        )


    def test_cycle_requests_approval_for_approval_required_candidate(self):
        candidates = [
            {
                "candidate_id": "candidate-001",
                "status": "candidate",
                "next_action": "approval_required",
            }
        ]

        controller, discovery, hunter, approval = build_controller(
            candidates
        )

        result = controller.run_cycle("data quality freelance work")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            discovery.queries,
            ["data quality freelance work"],
        )
        self.assertEqual(
            hunter.promotion_requests,
            ["candidate-001"],
        )
        self.assertEqual(
            approval.lookups,
            [
                (
                    "promote_work_candidate",
                    "candidate-001",
                )
            ],
        )

    def test_cycle_does_not_duplicate_active_approval(self):
        candidates = [
            {
                "candidate_id": "candidate-002",
                "status": "candidate",
                "next_action": "approval_required",
            }
        ]

        controller, discovery, hunter, approval = build_controller(
            candidates,
            active_ids={"candidate-002"},
        )

        result = controller.run_cycle("coding freelance work")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            discovery.queries,
            ["coding freelance work"],
        )
        self.assertEqual(hunter.promotion_requests, [])
        self.assertEqual(
            approval.lookups,
            [
                (
                    "promote_work_candidate",
                    "candidate-002",
                )
            ],
        )

    def test_cycle_ignores_candidates_not_ready_for_approval(self):
        candidates = [
            {
                "candidate_id": "candidate-hold",
                "status": "candidate",
                "next_action": "hold",
            },
            {
                "candidate_id": "candidate-approved",
                "status": "candidate",
                "next_action": "approval_required",
            },
            {
                "candidate_id": "candidate-other",
                "status": "rejected",
                "next_action": "approval_required",
            },
        ]

        controller, discovery, hunter, approval = build_controller(
            candidates
        )

        result = controller.run_cycle("online work")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            hunter.promotion_requests,
            ["candidate-approved"],
        )

        self.assertEqual(
            approval.lookups,
            [
                (
                    "promote_work_candidate",
                    "candidate-approved",
                )
            ],
        )

    def test_cycle_registers_approved_work_and_creates_mission(self):
        candidates = [
            {
                "candidate_id": "candidate-approved",
                "status": "candidate",
                "next_action": "approval_required",
                "lane": "coding",
            }
        ]

        orchestrator = FakeAutonomousWorkOrchestrator()

        controller, discovery, hunter, approval = build_controller(
            candidates,
            approved_ids={"candidate-approved"},
            autonomous_work_orchestrator=orchestrator,
        )

        result = controller.run_cycle("coding freelance work")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            approval.approved_lookups,
            [
                (
                    "promote_work_candidate",
                    "candidate-approved",
                )
            ],
        )
        self.assertEqual(
            hunter.registration_requests,
            [
                (
                    "candidate-approved",
                    "approval_approved",
                )
            ],
        )
        self.assertEqual(
            orchestrator.mission_lookups,
            ["opp_authoritative_001"],
        )
        self.assertEqual(
            orchestrator.mission_requests,
            [
                {
                    "opportunity_id": "opp_authoritative_001",
                    "lane": "coding",
                    "current_step": "approved opportunity registered",
                    "next_action": "investigate opportunity",
                }
            ],
        )
        self.assertEqual(
            result["approved_work"]["status"],
            "completed",
        )
        self.assertEqual(
            result["approved_work"]["registered"],
            ["opp_authoritative_001"],
        )


    def test_cycle_advances_approved_mission_to_investigation(self):
        candidates = [
            {
                "candidate_id": "candidate-approved",
                "status": "candidate",
                "next_action": "approval_required",
                "lane": "coding",
            }
        ]

        orchestrator = FakeAutonomousWorkOrchestrator()
        mission_runner = FakeAutonomousWorkMissionRunner()

        controller, discovery, hunter, approval = build_controller(
            candidates,
            approved_ids={"candidate-approved"},
            autonomous_work_orchestrator=orchestrator,
            autonomous_work_mission_runner=mission_runner,
        )

        result = controller.run_cycle("coding freelance work")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            mission_runner.investigation_requests,
            ["mission_test_001"],
        )
        self.assertEqual(
            result["mission_progress"]["status"],
            "completed",
        )
        self.assertEqual(
            result["mission_progress"]["processed"],
            [
                {
                    "status": "qualified",
                    "mission_id": "mission_test_001",
                    "mission": {
                        "mission_id": "mission_test_001",
                        "state": "QUALIFIED",
                    },
                },
                {
                    "status": "prepared",
                    "mission_id": "mission_test_001",
                    "mission": {
                        "mission_id": "mission_test_001",
                        "state": "MISSION_PREPARED",
                    },
                },
                {
                    "status": "approval_required",
                    "mission_id": "mission_test_001",
                    "approval_id": "approval_mission_test_001",
                    "mission": {
                        "mission_id": "mission_test_001",
                        "state": "APPROVAL_PENDING",
                    },
                    "notified": True,
                },
            ],
        )


    def test_cycle_resumes_pending_mission_and_authorizes_it(self):
        candidates = [
            {
                "candidate_id": "candidate-approved",
                "status": "candidate",
                "next_action": "approval_required",
                "lane": "coding",
            }
        ]

        orchestrator = FakeAutonomousWorkOrchestrator()
        orchestrator.missions["mission_test_001"] = {
            "mission_id": "mission_test_001",
            "opportunity_id": "opp_authoritative_001",
            "lane": "coding",
            "state": "APPROVAL_PENDING",
            "approval_id": "approval_mission_test_001",
        }

        mission_runner = FakeAutonomousWorkMissionRunner()

        controller, discovery, hunter, approval = build_controller(
            candidates,
            autonomous_work_orchestrator=orchestrator,
            autonomous_work_mission_runner=mission_runner,
        )

        result = controller._advance_autonomous_work_missions(
            [orchestrator.missions["mission_test_001"]]
        )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            mission_runner.authorization_requests,
            ["mission_test_001"],
        )
        self.assertEqual(
            mission_runner.investigation_requests,
            [],
        )
        self.assertEqual(
            result["processed"][0]["status"],
            "authorized",
        )

    def test_cycle_prepares_qualified_mission_and_requests_approval(self):
        candidates = [
            {
                "candidate_id": "candidate-approved",
                "status": "candidate",
                "next_action": "approval_required",
                "lane": "coding",
            }
        ]

        orchestrator = FakeAutonomousWorkOrchestrator()
        mission_runner = FakeAutonomousWorkMissionRunner()

        controller, discovery, hunter, approval = build_controller(
            candidates,
            approved_ids={"candidate-approved"},
            autonomous_work_orchestrator=orchestrator,
            autonomous_work_mission_runner=mission_runner,
        )

        result = controller.run_cycle("coding freelance work")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(
            mission_runner.investigation_requests,
            ["mission_test_001"],
        )
        self.assertEqual(
            mission_runner.prepare_requests,
            ["mission_test_001"],
        )
        self.assertEqual(
            mission_runner.approval_requests,
            ["mission_test_001"],
        )

    def test_expired_promotion_approval_is_not_re_requested(self):
        candidates = [
            {
                "candidate_id": "candidate-expired-001",
                "status": "candidate",
                "next_action": "approval_required",
                "metadata": {
                    "promotion_approval": {
                        "approval_id": "approval_expired_001",
                        "status": "expired",
                    },
                },
            }
        ]

        controller, discovery, hunter, approval = build_controller(candidates)

        result = controller.run_cycle("online work")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(hunter.promotion_requests, [])
        self.assertIn(
            ("promote_work_candidate", "candidate-expired-001"),
            approval.lookups,
        )

    def test_disabled_runtime_does_not_request_approval(self):
        candidates = [
            {
                "candidate_id": "candidate-003",
                "status": "candidate",
                "next_action": "approval_required",
            }
        ]

        discovery = FakeDiscoveryCoordinator()
        hunter = FakeWorkHunter(candidates)
        approval = FakeApprovalService()

        controller = RuntimeController(
            configuration=FakeConfiguration(enabled=False),
            maintenance_monitor=FakeMaintenanceMonitor(),
            recovery_manager=FakeRecoveryManager(),
            work_opportunity_discovery_coordinator=discovery,
            work_hunter=hunter,
            approval_service=approval,
        )

        result = controller.run_cycle("online work")

        self.assertEqual(result["status"], "disabled")
        self.assertEqual(discovery.queries, [])
        self.assertEqual(hunter.promotion_requests, [])
        self.assertEqual(approval.lookups, [])


if __name__ == "__main__":
    unittest.main()
