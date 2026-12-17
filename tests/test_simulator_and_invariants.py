"""Automated unit tests for AnomaPay Privacy Lab simulator, invariants, visibility, and evidence."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from anomapay_privacy_lab import (
    AnomaPayLabSimulator,
    NullifierAlreadySpentError,
    ValidationError,
    build_three_perspectives,
    canonical_json,
    compute_sha256_hex,
)
from anomapay_privacy_lab.curriculum import get_curriculum_bundle

ROOT = Path(__file__).resolve().parent.parent


def test_initial_state_invariants() -> None:
    sim = AnomaPayLabSimulator()
    snap = sim.snapshot()
    assert snap["simulation_mode"] == "EDUCATIONAL_SIMULATION"
    assert snap["invariants"]["conserved"] is True
    assert snap["invariants"]["nullifiers_unique"] is True
    assert snap["shielded_pool_tvl"]["USDC"] == 0.0
    assert snap["users"]["alice"]["transparent"]["USDC"] == 1000.0


def test_mint_transfers_transparent_to_shielded_and_conserves_supply() -> None:
    sim = AnomaPayLabSimulator()
    evt = sim.mint("alice", "USDC", 250.0)
    assert evt["operation"] == "MINT"
    assert evt["pool_tvl_after"] == 250.0
    snap = sim.snapshot()
    assert snap["users"]["alice"]["transparent"]["USDC"] == 750.0
    assert snap["users"]["alice"]["shielded"]["USDC"] == 250.0
    assert snap["invariants"]["tokens"]["USDC"]["conserved"] is True


def test_shielded_transfer_keeps_pool_tvl_constant_and_splits_change() -> None:
    sim = AnomaPayLabSimulator()
    sim.mint("alice", "USDC", 250.0)
    evt = sim.shielded_transfer("alice", "bob", "USDC", 100.0)
    assert evt["operation"] == "TRANSFER"
    assert len(evt["nullifiers"]) == 1
    assert len(evt["created_resources"]) == 2  # recipient 100 + alice change 150
    assert evt["pool_tvl_after"] == 250.0
    snap = sim.snapshot()
    assert snap["users"]["alice"]["shielded"]["USDC"] == 150.0
    assert snap["users"]["bob"]["shielded"]["USDC"] == 100.0
    assert snap["invariants"]["tokens"]["USDC"]["conserved"] is True


def test_burn_withdraws_to_evm_and_decreases_pool_tvl() -> None:
    sim = AnomaPayLabSimulator()
    sim.mint("alice", "USDC", 250.0)
    sim.shielded_transfer("alice", "bob", "USDC", 100.0)
    evt = sim.burn("bob", "USDC", 40.0)
    assert evt["operation"] == "BURN"
    assert evt["pool_tvl_after"] == 210.0
    snap = sim.snapshot()
    assert snap["users"]["bob"]["shielded"]["USDC"] == 60.0
    assert snap["users"]["bob"]["transparent"]["USDC"] == 290.0
    assert snap["invariants"]["tokens"]["USDC"]["conserved"] is True


def test_overspend_blocked_on_mint_transfer_and_burn() -> None:
    sim = AnomaPayLabSimulator()
    with pytest.raises(ValidationError, match="Insufficient transparent"):
        sim.mint("alice", "USDC", 5000.0)

    sim.mint("alice", "USDC", 100.0)
    with pytest.raises(ValidationError, match="Insufficient shielded"):
        sim.shielded_transfer("alice", "bob", "USDC", 200.0)
    with pytest.raises(ValidationError, match="Insufficient shielded"):
        sim.burn("alice", "USDC", 150.0)


@pytest.mark.parametrize("bad_amount", [0, -10, float("nan"), float("inf"), 1.234, True])
def test_invalid_amounts_rejected_fail_closed(bad_amount: object) -> None:
    sim = AnomaPayLabSimulator()
    with pytest.raises(ValidationError):
        sim.mint("alice", "USDC", bad_amount)  # type: ignore[arg-type]


def test_self_transfer_and_unknown_entities_rejected() -> None:
    sim = AnomaPayLabSimulator()
    sim.mint("alice", "USDC", 100.0)
    with pytest.raises(ValidationError, match="distinct"):
        sim.shielded_transfer("alice", "alice", "USDC", 10.0)
    with pytest.raises(ValidationError, match="Unknown user"):
        sim.mint("mallory", "USDC", 10.0)
    with pytest.raises(ValidationError, match="Unsupported token"):
        sim.mint("alice", "DOGE", 10.0)


def test_double_spend_nullifier_blocked_fail_closed() -> None:
    sim = AnomaPayLabSimulator()
    sim.mint("alice", "USDC", 100.0)
    res_id = sim.resources[0].resource_id
    sim.consume_specific_resource(res_id)
    with pytest.raises(NullifierAlreadySpentError, match="Double-spend blocked"):
        sim.consume_specific_resource(res_id)


def test_reset_restores_clean_deterministic_state() -> None:
    sim = AnomaPayLabSimulator()
    sim.mint("alice", "BNB", 4.0)
    sim.shielded_transfer("alice", "carol", "BNB", 2.5)
    sim.reset()
    snap = sim.snapshot()
    assert snap["events_count"] == 0
    assert snap["spent_nullifiers_count"] == 0
    assert snap["shielded_pool_tvl"]["BNB"] == 0.0
    assert snap["users"]["alice"]["transparent"]["BNB"] == 10.0


def test_three_perspectives_privacy_guarantees() -> None:
    sim = AnomaPayLabSimulator()
    e_mint = sim.mint("alice", "USDC", 250.0)
    e_xfer = sim.shielded_transfer("alice", "bob", "USDC", 100.0)
    e_burn = sim.burn("bob", "USDC", 40.0)
    snap = sim.snapshot()

    p_mint = build_three_perspectives(e_mint, snap)
    assert p_mint["perspectives"]["public_observer"]["knows_sender_identity"] is True
    assert p_mint["perspectives"]["public_observer"]["knows_exact_amount"] is True

    p_xfer = build_three_perspectives(e_xfer, snap)
    pub_x = p_xfer["perspectives"]["public_observer"]
    assert pub_x["knows_sender_identity"] is False
    assert pub_x["knows_recipient_identity"] is False
    assert pub_x["knows_exact_amount"] is False
    assert p_xfer["perspectives"]["recipient"]["knows_sender_identity"] is False
    assert p_xfer["perspectives"]["recipient"]["knows_exact_amount"] is True
    assert "witness" in p_xfer["trust_boundary_disclosure"]["proving_service_note"]

    p_burn = build_three_perspectives(e_burn, snap)
    assert p_burn["perspectives"]["public_observer"]["knows_recipient_identity"] is True
    assert p_burn["perspectives"]["public_observer"]["knows_sender_identity"] is False


def test_canonical_hash_determinism() -> None:
    a = {"b": 2, "a": {"d": 4, "c": 3}}
    b = {"a": {"c": 3, "d": 4}, "b": 2}
    assert canonical_json(a) == canonical_json(b)
    assert compute_sha256_hex(a) == compute_sha256_hex(b)
    assert len(compute_sha256_hex(a)) == 64


def test_official_sources_and_manifest_verified() -> None:
    ev_path = ROOT / "evidence" / "official_sources.json"
    mf_path = ROOT / "docs" / "lab_manifest.json"
    assert ev_path.exists()
    assert mf_path.exists()

    ev = json.loads(ev_path.read_text(encoding="utf-8"))
    assert len(ev["sources"]) >= 7
    assert all(s["http_status"] == 200 and s["verified"] for s in ev["sources"])
    assert ev["github_anoma_org"]["http_status"] == 200
    assert len(ev["github_anoma_org"]["repositories"]) >= 5

    mf = json.loads(mf_path.read_text(encoding="utf-8"))
    expected_hash = compute_sha256_hex(
        {
            "project": mf["project"],
            "fetched_at_utc": mf["fetched_at_utc"],
            "official_sources": mf["official_sources"],
            "reference_walkthrough": mf["reference_walkthrough"],
        }
    )
    assert mf["manifest_sha256"] == expected_hash
    curr = get_curriculum_bundle()
    assert len(curr["onboarding_steps"]) == 3
    assert len(curr["quiz_questions"]) >= 5
