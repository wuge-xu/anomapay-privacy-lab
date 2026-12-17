"""Live official documentation & GitHub ecosystem verifier for AnomaPay Privacy Lab."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

OFFICIAL_DOC_TARGETS: list[dict[str, str]] = [
    {
        "id": "anomapay_intro",
        "title": "AnomaPay Introduction",
        "url": "https://docs.anoma.net/anoma-pay-introduction",
        "role": "Payment model, supported chains (incl. BNB Smart Chain), tokens, Shielded vs. Transparent definitions",
    },
    {
        "id": "anoma_sdk_overview",
        "title": "Anoma App SDK Overview (@anomaorg/anoma-app-sdk)",
        "url": "https://docs.anoma.net/sdk-overview",
        "role": "Domain/API/Lib/WASM architecture, Resources, Pay Addresses, Mint/Transfer/Burn orchestration",
    },
    {
        "id": "anomapay_privacy_guarantees",
        "title": "AnomaPay Privacy Guarantees",
        "url": "https://docs.anoma.net/anoma-pay-privacy-guarantees",
        "role": "What is hidden vs. visible (shielding/unshielding on Permit2/Forwarder, proving service witness scope)",
    },
    {
        "id": "anomapay_key_management",
        "title": "Anoma App SDK Key Management",
        "url": "https://docs.anoma.net/key-management",
        "role": "Four-key hierarchy (authority, nullifier, encryption, discovery) & Pay Address encoding",
    },
    {
        "id": "anomapay_resources",
        "title": "Anoma App SDK Resources",
        "url": "https://docs.anoma.net/resources",
        "role": "Encrypted UTXO-like resource fields (logic_ref, label_ref, quantity, value_ref, cnk, nonce)",
    },
    {
        "id": "anomapay_transfers",
        "title": "Anoma App SDK Transfers",
        "url": "https://docs.anoma.net/transfers",
        "role": "Mint (EVM->Shielded), Transfer (Shielded->Shielded), Burn (Shielded->EVM) flows",
    },
    {
        "id": "hackquest_bnb_privacy",
        "title": "HackQuest — BNB Privacy Hackathon (AnomaPay Track)",
        "url": "https://www.hackquest.io/hackathons/BNB-Privacy-Hackathon",
        "role": "Official track brief ($10,000 USD pool), submission requirements, and judging criteria",
    },
]

GITHUB_ANOMA_ORG_URL = "https://api.github.com/orgs/anoma/repos?sort=updated&per_page=10"

MECHANISM_MAPPING_TABLE: list[dict[str, str]] = [
    {
        "concept": "Shielded Pool & Protocol Adapter",
        "official_doc_source": "https://docs.anoma.net/anoma-pay-introduction",
        "official_mechanism": (
            "Anoma Protocol Adapter smart contract deployed on EVM chains (including BNB Smart Chain) "
            "acts as the anchor controlling shielded funds via Forwarder contracts and Permit2."
        ),
        "lab_simulation_representation": (
            "Educational Simulation: ProtocolAdapterLedger tracks public pool TVL per token while keeping "
            "internal shielded resource ownership opaque to public observers."
        ),
    },
    {
        "concept": "Discrete Encrypted Resources & Commitments",
        "official_doc_source": "https://docs.anoma.net/resources",
        "official_mechanism": (
            "Value is stored as immutable encrypted resources (logic_ref, label_ref, quantity, value_ref, "
            "nk commitment cnk, nonce, is_ephemeral) rather than plaintext account balances."
        ),
        "lab_simulation_representation": (
            "Educational Simulation: Resource objects with deterministic SHA-256 commitment_sha256, nonce, "
            "owner cnk binding, and UNSPENT/SPENT lifecycle."
        ),
    },
    {
        "concept": "Nullifiers & Double-Spend Prevention",
        "official_doc_source": "https://docs.anoma.net/key-management",
        "official_mechanism": (
            "Spending a resource derives a unique nullifier from the private nullifier key (nk) matching "
            "baked-in cnk = SHA-256(nk), queried via EnvioClient GraphQL."
        ),
        "lab_simulation_representation": (
            "Educational Simulation: Deterministic nullifier_sha256 derived on consume and checked against "
            "spent_nullifiers set (fail-closed NullifierAlreadySpentError)."
        ),
    },
    {
        "concept": "Four-Key Hierarchy & Pay Addresses",
        "official_doc_source": "https://docs.anoma.net/key-management",
        "official_mechanism": (
            "UserKeyring combines authorityKeyPair, nullifierKeyPair, encryptionKeyPair, and discoveryKeyPair "
            "into a shareable Pay Address for receiving encrypted resources."
        ),
        "lab_simulation_representation": (
            "Educational Simulation: Simulated public-only key fingerprints and pay_address labels "
            "(zero real private keys or wallet connections)."
        ),
    },
    {
        "concept": "Mint / Shielded Transfer / Burn Lifecycle",
        "official_doc_source": "https://docs.anoma.net/transfers",
        "official_mechanism": (
            "Mint moves ERC-20 tokens from EVM via Permit2 into shielded resources; Transfer consumes/creates "
            "shielded resources privately; Burn withdraws back to an EVM address."
        ),
        "lab_simulation_representation": (
            "Educational Simulation: Interactive state machine enforcing total balance conservation across "
            "Mint, Shielded Transfer, and Burn with one-click Reset Demo."
        ),
    },
    {
        "concept": "Honest Privacy Boundaries",
        "official_doc_source": "https://docs.anoma.net/anoma-pay-privacy-guarantees",
        "official_mechanism": (
            "Internal shielded transfers hide sender, recipient, and amount on-chain. However, initial Mint "
            "deposit and final Burn withdrawal EVM addresses are public, and Proving/Transaction services "
            "see witness data during proof generation."
        ),
        "lab_simulation_representation": (
            "Educational Simulation: Three-Perspective Privacy Visibility Explorer explicitly compares "
            "Sender, Recipient, and Public Observer views and discloses Proving Service witness scope."
        ),
    },
]


def _extract_title_and_snippet(html_bytes: bytes) -> tuple[str, str]:
    text = html_bytes.decode("utf-8", errors="replace")
    title_match = re.search(r"<title[^>]*>(.*?)</title>", text, flags=re.S | re.I)
    title = re.sub(r"\s+", " ", title_match.group(1)).strip() if title_match else ""
    cleaned = re.sub(r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>", " ", text, flags=re.S | re.I)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return title, cleaned[:400]


def fetch_official_sources(timeout_sec: int = 20) -> dict[str, Any]:
    """Fetch official AnomaPay docs, HackQuest track page, and public github.com/anoma metadata."""
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sources: list[dict[str, Any]] = []

    for target in OFFICIAL_DOC_TARGETS:
        url = target["url"]
        req = urllib.request.Request(url, headers={"User-Agent": "AnomaPay-Privacy-Lab-Verifier/0.1"})
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                raw = resp.read()
                sha256_hex = hashlib.sha256(raw).hexdigest()
                html_title, snippet = _extract_title_and_snippet(raw)
                sources.append(
                    {
                        "id": target["id"],
                        "title": target["title"],
                        "url": url,
                        "http_status": resp.status,
                        "content_bytes": len(raw),
                        "sha256": sha256_hex,
                        "html_title": html_title,
                        "excerpt": snippet,
                        "role": target["role"],
                        "verified": resp.status == 200 and len(raw) > 1000,
                    }
                )
        except Exception as exc:
            sources.append(
                {
                    "id": target["id"],
                    "title": target["title"],
                    "url": url,
                    "http_status": None,
                    "content_bytes": 0,
                    "sha256": None,
                    "error": str(exc),
                    "role": target["role"],
                    "verified": False,
                }
            )

    github_repos: list[dict[str, Any]] = []
    github_meta: dict[str, Any] = {"url": GITHUB_ANOMA_ORG_URL, "http_status": None, "sha256": None}
    try:
        req = urllib.request.Request(
            GITHUB_ANOMA_ORG_URL,
            headers={"User-Agent": "AnomaPay-Privacy-Lab-Verifier/0.1", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read()
            github_meta["http_status"] = resp.status
            github_meta["content_bytes"] = len(raw)
            github_meta["sha256"] = hashlib.sha256(raw).hexdigest()
            parsed = json.loads(raw.decode("utf-8"))
            for repo in parsed[:10]:
                github_repos.append(
                    {
                        "full_name": repo.get("full_name"),
                        "html_url": repo.get("html_url"),
                        "description": repo.get("description"),
                        "stargazers_count": repo.get("stargazers_count"),
                        "language": repo.get("language"),
                        "updated_at": repo.get("updated_at"),
                    }
                )
    except Exception as exc:
        github_meta["error"] = str(exc)

    return {
        "schema_version": "1.0.0",
        "simulation_disclaimer": (
            "Educational Simulation ($0.00): Official source metadata is fetched read-only over HTTPS. "
            "No mainnet transactions, wallet connections, or paid API calls are performed."
        ),
        "fetched_at_utc": fetched_at,
        "sources": sources,
        "github_anoma_org": {
            **github_meta,
            "repositories": github_repos,
        },
        "mechanism_mapping": MECHANISM_MAPPING_TABLE,
    }


def save_official_sources(out_path: Path, data: dict[str, Any]) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
