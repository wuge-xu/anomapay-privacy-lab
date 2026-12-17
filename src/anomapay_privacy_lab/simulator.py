"""Deterministic educational AnomaPay Resource Machine & Shielded Pool state machine."""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from typing import Any

SUPPORTED_TOKENS: dict[str, dict[str, Any]] = {
    "USDC": {"symbol": "USDC", "decimals": 2, "chain": "BNB Smart Chain (Simulated)"},
    "USDT": {"symbol": "USDT", "decimals": 2, "chain": "BNB Smart Chain (Simulated)"},
    "BNB": {"symbol": "BNB", "decimals": 2, "chain": "BNB Smart Chain (Simulated)"},
}

DEFAULT_USERS: dict[str, dict[str, Any]] = {
    "alice": {
        "id": "alice",
        "display_name": "Alice (Sender)",
        "evm_address": "0xA11CE00000000000000000000000000000000001",
        "transparent": {"USDC": 1000.0, "USDT": 500.0, "BNB": 10.0},
    },
    "bob": {
        "id": "bob",
        "display_name": "Bob (Recipient)",
        "evm_address": "0xB0B0000000000000000000000000000000000002",
        "transparent": {"USDC": 250.0, "USDT": 100.0, "BNB": 2.0},
    },
    "carol": {
        "id": "carol",
        "display_name": "Carol (Peer)",
        "evm_address": "0xCA20100000000000000000000000000000000003",
        "transparent": {"USDC": 300.0, "USDT": 200.0, "BNB": 3.0},
    },
}


class ValidationError(ValueError):
    """Raised when an invalid, negative, zero, or overspend operation is attempted."""


class NullifierAlreadySpentError(ValueError):
    """Raised when attempting to reuse/double-spend an already nullified resource."""


class InvariantViolationError(RuntimeError):
    """Raised if conservation or nullifier uniqueness invariants fail."""


def _sha256_tag(domain: str, payload: str) -> str:
    return hashlib.sha256(f"{domain}:{payload}".encode("utf-8")).hexdigest()


def _to_cents(amount: float | int) -> int:
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        raise ValidationError("Amount must be a finite positive number.")
    if not math.isfinite(amount):
        raise ValidationError("Amount must be finite.")
    if amount <= 0:
        raise ValidationError("Amount must be strictly greater than zero.")
    cents = round(float(amount) * 100)
    if cents <= 0:
        raise ValidationError("Amount must be at least 0.01 units.")
    if abs(float(amount) * 100 - cents) > 1e-6:
        raise ValidationError("Amount supports at most 2 decimal places in this simulation.")
    return int(cents)


def _from_cents(cents: int) -> float:
    return round(cents / 100.0, 2)


@dataclass
class UserKeyringSummary:
    """Simulated public-only AnomaPay 4-key hierarchy summary (never real private keys)."""

    user_id: str
    authority_pub: str
    nullifier_cnk: str
    encryption_pub: str
    discovery_pub: str
    pay_address: str

    @classmethod
    def for_user(cls, user_id: str) -> "UserKeyringSummary":
        auth = "02" + _sha256_tag("AUTH_PUB_SIM", user_id)[:64]
        cnk = _sha256_tag("CNK_SIM", user_id)
        enc = "03" + _sha256_tag("ENC_PUB_SIM", user_id)[:64]
        disc = "02" + _sha256_tag("DISC_PUB_SIM", user_id)[:64]
        pay_addr = "anomapay1sim_" + _sha256_tag("PAY_ADDR_SIM", f"{auth}:{cnk}:{enc}:{disc}")[:36]
        return cls(
            user_id=user_id,
            authority_pub=auth,
            nullifier_cnk=cnk,
            encryption_pub=enc,
            discovery_pub=disc,
            pay_address=pay_addr,
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "user_id": self.user_id,
            "authority_pub": self.authority_pub,
            "nullifier_cnk": self.nullifier_cnk,
            "encryption_pub": self.encryption_pub,
            "discovery_pub": self.discovery_pub,
            "pay_address": self.pay_address,
        }


@dataclass
class ShieldedResource:
    """Educational representation of an Anoma Resource Machine (ARM) encrypted note."""

    resource_id: str
    owner: str
    token: str
    amount_cents: int
    nonce: str
    cnk: str
    commitment_sha256: str
    encrypted_blob_preview: str
    status: str = "UNSPENT"  # UNSPENT | SPENT
    nullifier_sha256: str | None = None
    created_at_step: int = 0
    spent_at_step: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "resource_id": self.resource_id,
            "owner": self.owner,
            "token": self.token,
            "amount": _from_cents(self.amount_cents),
            "amount_cents": self.amount_cents,
            "nonce": self.nonce,
            "cnk": self.cnk,
            "commitment_sha256": self.commitment_sha256,
            "encrypted_blob_preview": self.encrypted_blob_preview,
            "status": self.status,
            "nullifier_sha256": self.nullifier_sha256,
            "created_at_step": self.created_at_step,
            "spent_at_step": self.spent_at_step,
        }


@dataclass
class AnomaPayLabSimulator:
    """Stateful educational simulator for Mint, Shielded Transfer, and Burn on BNB Smart Chain."""

    users: dict[str, dict[str, Any]] = field(default_factory=dict)
    keyrings: dict[str, UserKeyringSummary] = field(default_factory=dict)
    resources: list[ShieldedResource] = field(default_factory=list)
    spent_nullifiers: set[str] = field(default_factory=set)
    events: list[dict[str, Any]] = field(default_factory=list)
    initial_total_cents: dict[str, int] = field(default_factory=dict)
    step_counter: int = 0

    def __post_init__(self) -> None:
        if not self.users:
            self.reset()

    def reset(self) -> None:
        """Reset simulator to clean deterministic initial state."""
        self.users = {}
        self.keyrings = {}
        self.resources = []
        self.spent_nullifiers = set()
        self.events = []
        self.step_counter = 0
        self.initial_total_cents = {tok: 0 for tok in SUPPORTED_TOKENS}

        for uid, profile in DEFAULT_USERS.items():
            transparent_cents = {tok: _to_cents(val) for tok, val in profile["transparent"].items()}
            for tok, cval in transparent_cents.items():
                self.initial_total_cents[tok] += cval
            self.users[uid] = {
                "id": uid,
                "display_name": profile["display_name"],
                "evm_address": profile["evm_address"],
                "transparent_cents": transparent_cents,
            }
            self.keyrings[uid] = UserKeyringSummary.for_user(uid)

        self.verify_invariants()

    def _validate_user_and_token(self, user_id: str, token: str) -> None:
        if user_id not in self.users:
            raise ValidationError(f"Unknown user: {user_id}")
        if token not in SUPPORTED_TOKENS:
            raise ValidationError(f"Unsupported token: {token}")

    def _create_resource(self, owner: str, token: str, amount_cents: int) -> ShieldedResource:
        self.step_counter += 1
        seq = len(self.resources) + 1
        nonce = _sha256_tag("NONCE_SIM", f"{self.step_counter}:{seq}:{owner}:{token}:{amount_cents}")[:24]
        cnk = self.keyrings[owner].nullifier_cnk
        commitment = _sha256_tag("ARM_COMMITMENT_V1", f"{owner}|{token}|{amount_cents}|{nonce}|{cnk}")
        encrypted_blob = "0x" + _sha256_tag("ARM_CIPHERTEXT_V1", f"{commitment}:{nonce}")[:48]
        res = ShieldedResource(
            resource_id=f"res-{seq:04d}",
            owner=owner,
            token=token,
            amount_cents=amount_cents,
            nonce=nonce,
            cnk=cnk,
            commitment_sha256=commitment,
            encrypted_blob_preview=encrypted_blob,
            status="UNSPENT",
            created_at_step=self.step_counter,
        )
        self.resources.append(res)
        return res

    def _consume_user_resources(self, owner: str, token: str, amount_cents: int) -> tuple[list[ShieldedResource], int]:
        unspent = [
            r
            for r in self.resources
            if r.owner == owner and r.token == token and r.status == "UNSPENT"
        ]
        available = sum(r.amount_cents for r in unspent)
        if available < amount_cents:
            raise ValidationError(
                f"Insufficient shielded {token} balance for {owner}: "
                f"requested {_from_cents(amount_cents)}, available {_from_cents(available)}."
            )
        selected: list[ShieldedResource] = []
        acc = 0
        for res in unspent:
            selected.append(res)
            acc += res.amount_cents
            if acc >= amount_cents:
                break

        for res in selected:
            self.consume_specific_resource(res.resource_id)

        change_cents = acc - amount_cents
        return selected, change_cents

    def consume_specific_resource(self, resource_id: str) -> str:
        """Consume a specific resource by ID, enforcing strict nullifier double-spend guard."""
        target = next((r for r in self.resources if r.resource_id == resource_id), None)
        if target is None:
            raise ValidationError(f"Resource not found: {resource_id}")
        nullifier = _sha256_tag("ARM_NULLIFIER_V1", f"{target.commitment_sha256}|{target.cnk}|{target.nonce}")
        if target.status == "SPENT" or nullifier in self.spent_nullifiers:
            raise NullifierAlreadySpentError(
                f"Double-spend blocked: nullifier {nullifier[:16]}... for {resource_id} is already spent."
            )
        target.status = "SPENT"
        target.nullifier_sha256 = nullifier
        target.spent_at_step = self.step_counter
        self.spent_nullifiers.add(nullifier)
        return nullifier

    def mint(self, user_id: str, token: str, amount: float | int) -> dict[str, Any]:
        """Mint (Deposit): Transparent EVM Balance -> Shielded Pool Resource."""
        self._validate_user_and_token(user_id, token)
        amount_cents = _to_cents(amount)
        user = self.users[user_id]
        avail_cents = user["transparent_cents"][token]
        if avail_cents < amount_cents:
            raise ValidationError(
                f"Insufficient transparent {token} balance for {user_id}: "
                f"requested {_from_cents(amount_cents)}, available {_from_cents(avail_cents)}."
            )

        user["transparent_cents"][token] = avail_cents - amount_cents
        created = self._create_resource(user_id, token, amount_cents)

        event = {
            "event_id": f"evt-{len(self.events) + 1:04d}",
            "operation": "MINT",
            "simulation_label": "EDUCATIONAL_SIMULATION",
            "token": token,
            "amount": _from_cents(amount_cents),
            "amount_cents": amount_cents,
            "actor": user_id,
            "recipient": user_id,
            "evm_source": user["evm_address"],
            "evm_destination": None,
            "consumed_resources": [],
            "nullifiers": [],
            "created_resources": [created.to_dict()],
            "pool_tvl_after": _from_cents(self.pool_tvl_cents(token)),
            "conservation_ok": True,
        }
        self.events.append(event)
        self.verify_invariants()
        return event

    def shielded_transfer(
        self,
        sender_id: str,
        recipient_id: str,
        token: str,
        amount: float | int,
    ) -> dict[str, Any]:
        """Shielded Transfer: Shielded Resource -> Shielded Resource (sender & amount hidden on-chain)."""
        self._validate_user_and_token(sender_id, token)
        self._validate_user_and_token(recipient_id, token)
        if sender_id == recipient_id:
            raise ValidationError("Sender and recipient must be distinct participants.")
        amount_cents = _to_cents(amount)

        consumed, change_cents = self._consume_user_resources(sender_id, token, amount_cents)
        created_list: list[ShieldedResource] = [self._create_resource(recipient_id, token, amount_cents)]
        if change_cents > 0:
            created_list.append(self._create_resource(sender_id, token, change_cents))

        event = {
            "event_id": f"evt-{len(self.events) + 1:04d}",
            "operation": "TRANSFER",
            "simulation_label": "EDUCATIONAL_SIMULATION",
            "token": token,
            "amount": _from_cents(amount_cents),
            "amount_cents": amount_cents,
            "actor": sender_id,
            "recipient": recipient_id,
            "evm_source": None,
            "evm_destination": None,
            "consumed_resources": [r.to_dict() for r in consumed],
            "nullifiers": [r.nullifier_sha256 for r in consumed],
            "created_resources": [r.to_dict() for r in created_list],
            "pool_tvl_after": _from_cents(self.pool_tvl_cents(token)),
            "conservation_ok": True,
        }
        self.events.append(event)
        self.verify_invariants()
        return event

    def burn(
        self,
        user_id: str,
        token: str,
        amount: float | int,
        destination_evm: str | None = None,
    ) -> dict[str, Any]:
        """Burn (Withdrawal): Shielded Pool Resource -> Transparent EVM Balance."""
        self._validate_user_and_token(user_id, token)
        amount_cents = _to_cents(amount)
        consumed, change_cents = self._consume_user_resources(user_id, token, amount_cents)
        created_list: list[ShieldedResource] = []
        if change_cents > 0:
            created_list.append(self._create_resource(user_id, token, change_cents))

        user = self.users[user_id]
        user["transparent_cents"][token] += amount_cents
        dest_addr = destination_evm or user["evm_address"]

        event = {
            "event_id": f"evt-{len(self.events) + 1:04d}",
            "operation": "BURN",
            "simulation_label": "EDUCATIONAL_SIMULATION",
            "token": token,
            "amount": _from_cents(amount_cents),
            "amount_cents": amount_cents,
            "actor": user_id,
            "recipient": user_id,
            "evm_source": None,
            "evm_destination": dest_addr,
            "consumed_resources": [r.to_dict() for r in consumed],
            "nullifiers": [r.nullifier_sha256 for r in consumed],
            "created_resources": [r.to_dict() for r in created_list],
            "pool_tvl_after": _from_cents(self.pool_tvl_cents(token)),
            "conservation_ok": True,
        }
        self.events.append(event)
        self.verify_invariants()
        return event

    def user_shielded_cents(self, user_id: str, token: str) -> int:
        return sum(
            r.amount_cents
            for r in self.resources
            if r.owner == user_id and r.token == token and r.status == "UNSPENT"
        )

    def pool_tvl_cents(self, token: str) -> int:
        return sum(r.amount_cents for r in self.resources if r.token == token and r.status == "UNSPENT")

    def verify_invariants(self) -> dict[str, Any]:
        """Verify strict supply conservation, pool TVL equality, and nullifier uniqueness."""
        seen_nullifiers: set[str] = set()
        for res in self.resources:
            if res.owner not in self.users:
                raise InvariantViolationError(f"Resource {res.resource_id} has unknown owner {res.owner}")
            if res.amount_cents <= 0:
                raise InvariantViolationError(f"Resource {res.resource_id} has non-positive amount")
            if res.status == "SPENT":
                if not res.nullifier_sha256:
                    raise InvariantViolationError(f"Spent resource {res.resource_id} missing nullifier")
                if res.nullifier_sha256 in seen_nullifiers:
                    raise InvariantViolationError(f"Duplicate nullifier detected: {res.nullifier_sha256}")
                seen_nullifiers.add(res.nullifier_sha256)

        if seen_nullifiers != self.spent_nullifiers:
            raise InvariantViolationError("Spent nullifier index does not match spent resources.")

        conservation_summary: dict[str, dict[str, float | bool]] = {}
        for tok, initial_cents in self.initial_total_cents.items():
            transparent_sum = sum(u["transparent_cents"][tok] for u in self.users.values())
            shielded_sum = self.pool_tvl_cents(tok)
            if transparent_sum + shielded_sum != initial_cents:
                raise InvariantViolationError(
                    f"Conservation broken for {tok}: {transparent_sum} + {shielded_sum} != {initial_cents}"
                )
            conservation_summary[tok] = {
                "initial_supply": _from_cents(initial_cents),
                "transparent_total": _from_cents(transparent_sum),
                "shielded_pool_tvl": _from_cents(shielded_sum),
                "conserved": True,
            }

        return {
            "conserved": True,
            "nullifiers_unique": True,
            "spent_nullifier_count": len(self.spent_nullifiers),
            "tokens": conservation_summary,
        }

    def snapshot(self) -> dict[str, Any]:
        """Return deterministic JSON-serializable state snapshot."""
        invariants = self.verify_invariants()
        users_view: dict[str, Any] = {}
        for uid, u in self.users.items():
            users_view[uid] = {
                "id": uid,
                "display_name": u["display_name"],
                "evm_address": u["evm_address"],
                "transparent": {tok: _from_cents(c) for tok, c in u["transparent_cents"].items()},
                "shielded": {tok: _from_cents(self.user_shielded_cents(uid, tok)) for tok in SUPPORTED_TOKENS},
                "keyring_public": self.keyrings[uid].to_dict(),
            }
        return {
            "simulation_mode": "EDUCATIONAL_SIMULATION",
            "chain": "BNB Smart Chain (Simulated Anoma Protocol Adapter)",
            "users": users_view,
            "shielded_pool_tvl": {tok: _from_cents(self.pool_tvl_cents(tok)) for tok in SUPPORTED_TOKENS},
            "unspent_resources_count": sum(1 for r in self.resources if r.status == "UNSPENT"),
            "spent_nullifiers_count": len(self.spent_nullifiers),
            "events_count": len(self.events),
            "invariants": invariants,
        }
