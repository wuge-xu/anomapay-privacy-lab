"""Guided 3-step onboarding curriculum & interactive quiz grounded in AnomaPay official docs."""

from __future__ import annotations

from typing import Any

ONBOARDING_STEPS: list[dict[str, Any]] = [
    {
        "step_number": 1,
        "title": "Transparent EVM Balances vs. the Shielded Pool",
        "summary": (
            "On public EVM chains like BNB Smart Chain, anyone knowing your 0x address can inspect "
            "your ERC-20 balance and counterparties. AnomaPay introduces a Shielded Pool anchored by "
            "the Anoma Protocol Adapter and Forwarder contracts."
        ),
        "key_takeaway": (
            "Mint (Deposit) moves ERC-20 tokens via Permit2 into the shielded pool. While total pool "
            "TVL is public, ownership inside the pool is encrypted."
        ),
        "try_in_lab": "Run a Mint (e.g., Alice deposits 250 USDC) and watch total supply remain strictly conserved.",
        "official_ref": "https://docs.anoma.net/anoma-pay-introduction",
    },
    {
        "step_number": 2,
        "title": "ARM Resources, Commitments & Nullifiers",
        "summary": (
            "Instead of plaintext account balances, the Anoma Resource Machine (ARM) stores value as "
            "immutable encrypted Resources. Each transfer consumes existing resources (emitting unique "
            "nullifier tags) and creates new encrypted resource commitments."
        ),
        "key_takeaway": (
            "Nullifiers prevent double-spends (verified via Envio GraphQL) without revealing which "
            "prior commitment was spent—breaking public transaction graph linkability."
        ),
        "try_in_lab": "Run a Shielded Transfer (Alice -> Bob 100 USDC) and test the Double-Spend Nullifier Guard.",
        "official_ref": "https://docs.anoma.net/resources",
    },
    {
        "step_number": 3,
        "title": "Four-Key Hierarchy & Honest Privacy Boundaries",
        "summary": (
            "Every AnomaPay UserKeyring contains 4 key pairs: Authority (signs action tree), "
            "Nullifier (cnk = SHA-256(nk)), Encryption (decrypts own balances), and Discovery "
            "(lets the Indexer route incoming notes), encoded into one shareable Pay Address."
        ),
        "key_takeaway": (
            "Internal shielded transfers hide sender, recipient, and amount on-chain. However, Mint "
            "deposits and Burn withdrawals touch public EVM addresses, and the Proving Service sees "
            "witness data during proof generation (though it cannot spend your funds)."
        ),
        "try_in_lab": "Compare Sender, Recipient, and Public Observer views across Mint, Transfer, and Burn.",
        "official_ref": "https://docs.anoma.net/anoma-pay-privacy-guarantees",
    },
]

QUIZ_QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "q1",
        "question": "In AnomaPay on BNB Smart Chain, what happens to the total Shielded Pool TVL during an internal Shielded Transfer between Alice and Bob?",
        "options": [
            "It increases by the transfer amount.",
            "It stays unchanged while old resource nullifiers are spent and new encrypted commitments are created.",
            "It resets to zero after each proof.",
        ],
        "correct_index": 1,
        "explanation": (
            "An internal Shielded Transfer consumes Alice's shielded resource(s) and creates new encrypted "
            "resource(s) inside the same pool—total pool TVL remains unchanged."
        ),
        "official_ref": "https://docs.anoma.net/transfers",
    },
    {
        "id": "q2",
        "question": "Which key pair in @anomaorg/anoma-app-sdk's four-key UserKeyring proves the right to spend a resource via a unique tag without revealing which commitment was consumed?",
        "options": [
            "discoveryKeyPair",
            "encryptionKeyPair",
            "nullifierKeyPair (with cnk = SHA-256(nk))",
        ],
        "correct_index": 2,
        "explanation": (
            "The nullifier key commitment (cnk) is baked into each resource; spending derives a unique "
            "nullifier from nk so double-spends are blocked while preserving unlinkability."
        ),
        "official_ref": "https://docs.anoma.net/key-management",
    },
    {
        "id": "q3",
        "question": "According to AnomaPay's official Privacy Guarantees, what remains visible on-chain to a Public Observer?",
        "options": [
            "Only internal shielded transfer amounts.",
            "Initial Mint (deposit) and final Burn (withdrawal) EVM addresses/amounts, plus total pool balance, spent nullifiers, and encrypted blobs.",
            "Nothing at all is ever visible on EVM.",
        ],
        "correct_index": 1,
        "explanation": (
            "Shielding (Mint via Permit2/Forwarder) and unshielding (Burn) interact with public EVM addresses. "
            "Internal shielded transfers hide sender, recipient, and amount on-chain."
        ),
        "official_ref": "https://docs.anoma.net/anoma-pay-privacy-guarantees",
    },
    {
        "id": "q4",
        "question": "Can AnomaPay's Proving Service or Transaction Service steal a user's shielded funds when generating a zero-knowledge proof?",
        "options": [
            "No—private keys authorizing resource consumption remain client-side, though the Proving Service temporarily sees witness metadata during proving.",
            "Yes—users must upload their raw authority private key to the Proving Service.",
            "Proving Services only operate on centralized SQL databases without proofs.",
        ],
        "correct_index": 0,
        "explanation": (
            "Per docs.anoma.net/anoma-pay-privacy-guarantees, private keys stay on the user's device, so "
            "the Proving Service cannot steal funds even though it receives witness data to generate proofs."
        ),
        "official_ref": "https://docs.anoma.net/anoma-pay-privacy-guarantees",
    },
    {
        "id": "q5",
        "question": "What does a shareable AnomaPay Pay Address encode?",
        "options": [
            "Only a single 20-byte EVM 0x address.",
            "The user's four public keys (authority, nullifier, encryption, discovery) so senders can encrypt resources for the recipient.",
            "A user's unencrypted private mnemonic phrase.",
        ],
        "correct_index": 1,
        "explanation": (
            "Pay Addresses encode a user's four public keys into a single shareable string; senders decode it "
            "to encrypt new resources for the recipient."
        ),
        "official_ref": "https://docs.anoma.net/sdk-overview",
    },
]


def get_curriculum_bundle() -> dict[str, Any]:
    return {
        "onboarding_steps": ONBOARDING_STEPS,
        "quiz_questions": QUIZ_QUESTIONS,
    }
