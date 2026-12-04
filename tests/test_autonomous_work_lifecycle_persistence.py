import pytest

from core.autonomous_work_orchestrator import AutonomousWorkOrchestrator


def _advance_to_verification(orchestrator, opportunity_id):
    mission = orchestrator.create_mission(opportunity_id, "coding")
    for state in (
        "INVESTIGATING",
        "QUALIFIED",
        "MISSION_PREPARED",
        "APPROVAL_PENDING",
        "AUTHORIZED",
        "EXECUTING",
        "VERIFYING",
    ):
        orchestrator.transition(mission["mission_id"], state)
    return mission


def test_create_mission_is_idempotent_by_opportunity(tmp_path):
    orchestrator = AutonomousWorkOrchestrator(str(tmp_path / "missions.json"))
    first = orchestrator.create_mission("opp-1", "xyfuss_capability")
    second = orchestrator.create_mission("opp-1", "xyfuss_capability")
    assert first["mission_id"] == second["mission_id"]
    assert len(orchestrator.missions) == 1


def test_delivery_and_completion_require_evidence(tmp_path):
    orchestrator = AutonomousWorkOrchestrator(str(tmp_path / "missions.json"))
    mission = _advance_to_verification(orchestrator, "opp-2")
    with pytest.raises(ValueError, match="delivery evidence"):
        orchestrator.transition(mission["mission_id"], "DELIVERED")

    orchestrator.transition(
        mission["mission_id"], "DELIVERED",
        evidence={"verified": True, "deliverables": ["report"]},
    )
    orchestrator.record_customer_acceptance(
        mission["mission_id"], accepted=True,
        evidence={"customer_confirmation_id": "accept-1"},
    )
    orchestrator.record_payment(
        mission["mission_id"], "pending", expected_amount=125,
        currency="USD", source="contract",
    )
    with pytest.raises(ValueError, match="Payment evidence"):
        orchestrator.record_payment(
            mission["mission_id"], "received", actual_amount=125,
            currency="USD", source="provider", transaction_id="tx-1",
        )
    orchestrator.record_payment(
        mission["mission_id"], "received", actual_amount=125,
        currency="USD", source="provider", transaction_id="tx-1",
        evidence={"verified": True, "provider_receipt": "receipt-1"},
    )
    with pytest.raises(ValueError, match="Confirmed payment evidence"):
        orchestrator.transition(mission["mission_id"], "RECONCILING")
    orchestrator.transition(
        mission["mission_id"], "RECONCILING",
        evidence={"verified": True, "evidence": "provider receipt tx-1"},
    )


def test_payment_confirmation_then_completion_and_learning(tmp_path):
    orchestrator = AutonomousWorkOrchestrator(str(tmp_path / "missions.json"))
    mission = _advance_to_verification(orchestrator, "opp-3")
    orchestrator.transition(
        mission["mission_id"], "DELIVERED",
        evidence={"verified": True, "deliverables": ["artifact"]},
    )
    orchestrator.record_customer_acceptance(
        mission["mission_id"], accepted=True, evidence="acceptance id",
    )
    orchestrator.record_payment(
        mission["mission_id"], "received", expected_amount=50,
        actual_amount=50, currency="ZAR", source="payment provider",
        transaction_id="txn-50",
        evidence={"verified": True, "receipt": "proof"},
    )
    orchestrator.transition(
        mission["mission_id"], "RECONCILING",
        evidence={"verified": True, "evidence": "reconciled payment txn-50"},
    )
    orchestrator.transition(
        mission["mission_id"], "COMPLETED",
        evidence={"verified": True, "evidence": "reconciliation complete"},
    )
    orchestrator.record_learning(mission["mission_id"], {"lesson": "outcome verified"})
    assert orchestrator.get_mission(mission["mission_id"])["state"] == "LEARNED"


def test_restart_recovers_inflight_mission_for_inspection(tmp_path):
    path = tmp_path / "missions.json"
    orchestrator = AutonomousWorkOrchestrator(str(path))
    mission = orchestrator.create_mission("opp-4", "coding")
    for state in ("INVESTIGATING", "QUALIFIED", "MISSION_PREPARED", "APPROVAL_PENDING", "AUTHORIZED", "EXECUTING"):
        orchestrator.transition(mission["mission_id"], state)
    restored = AutonomousWorkOrchestrator(str(path))
    recovered = restored.get_mission(mission["mission_id"])
    assert recovered["state"] == "RECOVERING"
    assert restored.recover_interrupted(mission["mission_id"])["status"] == "inspection_required"


def test_retry_is_bounded_and_persistent(tmp_path):
    path = tmp_path / "missions.json"
    orchestrator = AutonomousWorkOrchestrator(str(path), max_attempts=1)
    mission = orchestrator.create_mission("opp-5", "coding")
    for state in ("INVESTIGATING", "QUALIFIED", "MISSION_PREPARED", "APPROVAL_PENDING", "AUTHORIZED", "EXECUTING"):
        orchestrator.transition(mission["mission_id"], state)
    restored = AutonomousWorkOrchestrator(str(path), max_attempts=1)
    result = restored.recover_interrupted(mission["mission_id"], retry=True)
    assert result["status"] == "retry_ready"
    assert result["mission"]["attempt_count"] == 1
    assert AutonomousWorkOrchestrator(str(path), max_attempts=1).get_mission(mission["mission_id"])["state"] == "EXECUTING"

def test_unverified_payment_receipt_is_rejected_without_mutation(tmp_path):
    orchestrator = AutonomousWorkOrchestrator(str(tmp_path / "missions.json"))
    mission = orchestrator.create_mission("opp-unverified-payment", "coding")

    with pytest.raises(ValueError, match="Payment evidence must be verified"):
        orchestrator.record_payment(
            mission["mission_id"],
            "received",
            actual_amount=100,
            currency="ZAR",
            source="claimed provider",
            transaction_id="unverified-tx",
            evidence={"verified": False, "receipt": "untrusted"},
        )

    stored = orchestrator.get_mission(mission["mission_id"])
    assert stored["state"] == "DISCOVERED"
    assert stored["payment"]["status"] == "expected"
    assert stored["payment"]["actual_amount"] is None
    assert stored["payment"].get("transaction_id") is None


def test_illegal_payment_transition_does_not_mutate_payment_record(tmp_path):
    orchestrator = AutonomousWorkOrchestrator(str(tmp_path / "missions.json"))
    mission = orchestrator.create_mission("opp-illegal-payment-transition", "coding")

    with pytest.raises(ValueError, match="cannot be recorded from mission state DISCOVERED"):
        orchestrator.record_payment(
            mission["mission_id"],
            "received",
            actual_amount=100,
            currency="ZAR",
            source="provider",
            transaction_id="tx-100",
            evidence={"verified": True, "provider_receipt": "receipt-100"},
        )

    stored = orchestrator.get_mission(mission["mission_id"])
    assert stored["state"] == "DISCOVERED"
    assert stored["payment"]["status"] == "expected"
    assert stored["payment"]["actual_amount"] is None
    assert stored["payment"].get("transaction_id") is None
