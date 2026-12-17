"""Three-Perspective Privacy Visibility Explorer & deterministic SHA-256 snapshot verifier."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def _normalize_for_canonical_json(obj: Any) -> Any:
    if isinstance(obj, float) and obj.is_integer():
        return int(obj)
    if isinstance(obj, list):
        return [_normalize_for_canonical_json(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _normalize_for_canonical_json(v) for k, v in obj.items()}
    return obj


def canonical_json(obj: Any) -> str:
    """Deterministic compact JSON matching browser JSON.stringify canonical key ordering."""
    return json.dumps(_normalize_for_canonical_json(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_sha256_hex(obj: Any) -> str:
    """Compute SHA-256 hex digest of canonical JSON representation."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def build_three_perspectives(event: dict[str, Any], snapshot: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build honest Sender / Recipient / Public Observer visibility matrix for an operation.

    Strictly aligned with https://docs.anoma.net/anoma-pay-privacy-guarantees
    and https://docs.anoma.net/transfers.
    """
    op = event.get("operation", "TRANSFER")
    token = event.get("token", "USDC")
    amount = event.get("amount", 0.0)
    actor = event.get("actor", "alice")
    recipient = event.get("recipient", "bob")
    nullifiers = event.get("nullifiers", [])
    created = event.get("created_resources", [])
    pool_tvl = event.get("pool_tvl_after", 0.0)

    commitments = [r.get("commitment_sha256") for r in created]
    ciphertexts = [r.get("encrypted_blob_preview") for r in created]

    if op == "MINT":
        sender_view = {
            "role": "Sender / Depositor",
            "actor": actor,
            "knows_sender_identity": True,
            "knows_recipient_identity": True,
            "knows_exact_amount": True,
            "knows_token_type": True,
            "visible_fields": {
                "operation": "MINT (EVM -> Shielded Pool)",
                "evm_depositor": event.get("evm_source"),
                "token": token,
                "amount": amount,
                "new_shielded_commitments": commitments,
                "permit2_forwarder_flow": "Signed Permit2 transfer into Anoma Forwarder",
            },
        }
        recipient_view = {
            "role": "Third-Party Peer",
            "actor": "bob (not involved in Alice's self-shielding Mint)",
            "knows_sender_identity": True,  # Mint deposit is public on EVM
            "knows_recipient_identity": False,  # Encrypted resource ownership inside pool is private
            "knows_exact_amount": True,  # EVM Permit2 Mint amount is public on-chain
            "knows_token_type": True,
            "visible_fields": {
                "observation": "Sees public EVM Mint tx into Forwarder, but cannot decrypt Alice's resulting shielded resource.",
                "decryptable_resources_for_peer": 0,
            },
        }
        public_observer_view = {
            "role": "Public On-Chain Observer (EVM + Protocol Adapter)",
            "knows_sender_identity": True,
            "knows_recipient_identity": False,
            "knows_exact_amount": True,
            "knows_token_type": True,
            "visible_fields": {
                "on_chain_event": "Permit2 Deposit -> Forwarder -> Protocol Adapter Mint",
                "public_depositor_evm": event.get("evm_source"),
                "public_deposit_amount": f"{amount} {token}",
                "new_commitments": commitments,
                "encrypted_resource_blobs": ciphertexts,
                "pool_tvl_after": f"{pool_tvl} {token}",
                "privacy_note": "Initial shielding (Mint) address & amount are public on EVM; subsequent internal transfers are shielded.",
            },
        }
    elif op == "BURN":
        sender_view = {
            "role": "Sender / Withdrawer",
            "actor": actor,
            "knows_sender_identity": True,
            "knows_recipient_identity": True,
            "knows_exact_amount": True,
            "knows_token_type": True,
            "visible_fields": {
                "operation": "BURN (Shielded Pool -> EVM)",
                "consumed_nullifiers": nullifiers,
                "evm_withdrawal_destination": event.get("evm_destination"),
                "token": token,
                "amount": amount,
                "change_commitments": commitments,
            },
        }
        recipient_view = {
            "role": "Third-Party Peer",
            "actor": "bob (external peer)",
            "knows_sender_identity": False,  # Does not know which earlier shielded deposit funded this burn
            "knows_recipient_identity": True,  # Withdrawal EVM destination is public on-chain
            "knows_exact_amount": True,
            "knows_token_type": True,
            "visible_fields": {
                "observation": "Sees public Burn payout to EVM address, but cannot link it to prior internal shielded transfers.",
            },
        }
        public_observer_view = {
            "role": "Public On-Chain Observer (EVM + Protocol Adapter)",
            "knows_sender_identity": False,
            "knows_recipient_identity": True,
            "knows_exact_amount": True,
            "knows_token_type": True,
            "visible_fields": {
                "on_chain_event": "Protocol Adapter Burn -> Forwarder -> EVM Payout",
                "spent_nullifiers": nullifiers,
                "public_withdrawal_evm": event.get("evm_destination"),
                "public_withdrawal_amount": f"{amount} {token}",
                "pool_tvl_after": f"{pool_tvl} {token}",
                "privacy_note": "Unshielding (Burn) destination EVM address & amount are public, while internal note lineage remains shielded.",
            },
        }
    else:  # TRANSFER (Shielded -> Shielded)
        sender_view = {
            "role": "Sender",
            "actor": actor,
            "knows_sender_identity": True,
            "knows_recipient_identity": True,
            "knows_exact_amount": True,
            "knows_token_type": True,
            "visible_fields": {
                "operation": "SHIELDED TRANSFER (Shielded -> Shielded)",
                "recipient_pay_address_user": recipient,
                "token": token,
                "amount": amount,
                "spent_nullifiers": nullifiers,
                "created_commitments": commitments,
            },
        }
        recipient_view = {
            "role": "Recipient",
            "actor": recipient,
            "knows_sender_identity": False,  # Unless out-of-band/memo shared, ARM note only proves receipt of amount
            "knows_recipient_identity": True,
            "knows_exact_amount": True,
            "knows_token_type": True,
            "visible_fields": {
                "operation": "Discovers incoming encrypted resource via discoveryKeyPair",
                "decrypted_token": token,
                "decrypted_amount": amount,
                "decrypted_commitment": commitments[0] if commitments else None,
                "sender_other_balances": "HIDDEN (cannot view sender's remaining resources or change note)",
            },
        }
        public_observer_view = {
            "role": "Public On-Chain Observer (EVM + Envio Nullifier Indexer)",
            "knows_sender_identity": False,
            "knows_recipient_identity": False,
            "knows_exact_amount": False,
            "knows_token_type": False,
            "visible_fields": {
                "on_chain_event": "Anoma Protocol Adapter Proof Verified (Shielded Transfer)",
                "sender": "SHIELDED (Hidden)",
                "recipient": "SHIELDED (Hidden)",
                "amount": "SHIELDED (Encrypted in ARM Resource)",
                "token_type": "SHIELDED (Opaque label_ref inside proof)",
                "spent_nullifiers": nullifiers,
                "new_commitments": commitments,
                "encrypted_resource_blobs": ciphertexts,
                "pool_tvl_after": f"{pool_tvl} {token} (UNCHANGED by internal transfer)",
            },
        }

    trust_boundary_disclosure = {
        "proving_service_note": (
            "Per AnomaPay Privacy Guarantees (docs.anoma.net/anoma-pay-privacy-guarantees): "
            "Currently, the Proving Service and Transaction Service receive transaction witness data "
            "to generate zero-knowledge proofs on the user's behalf. They cannot steal funds "
            "(authority & nullifier private keys remain client-side), but they do have temporary "
            "visibility into witness metadata during proof generation."
        ),
        "simulation_disclaimer": "Educational Simulation — deterministic local model, zero real ZK proving or mainnet broadcast.",
    }

    receipt_payload = {
        "event_id": event.get("event_id"),
        "operation": op,
        "simulation_label": "EDUCATIONAL_SIMULATION",
        "perspectives": {
            "sender": sender_view,
            "recipient": recipient_view,
            "public_observer": public_observer_view,
        },
        "trust_boundary_disclosure": trust_boundary_disclosure,
        "snapshot_summary": snapshot.get("invariants") if snapshot else None,
    }
    receipt_payload["receipt_sha256"] = compute_sha256_hex(
        {
            "event_id": receipt_payload["event_id"],
            "operation": receipt_payload["operation"],
            "perspectives": receipt_payload["perspectives"],
        }
    )
    return receipt_payload
