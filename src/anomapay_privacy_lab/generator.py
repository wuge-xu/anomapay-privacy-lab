"""Generate verified manifest and seed bundles for AnomaPay Privacy Lab static docs/."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .curriculum import get_curriculum_bundle
from .official_sources import fetch_official_sources, save_official_sources
from .simulator import AnomaPayLabSimulator
from .visibility import build_three_perspectives, compute_sha256_hex


def build_lab_manifest(
    evidence_path: Path,
    *,
    refresh_sources: bool = False,
) -> dict[str, Any]:
    if refresh_sources or not evidence_path.exists():
        evidence = fetch_official_sources()
        save_official_sources(evidence_path, evidence)
    else:
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))

    sim = AnomaPayLabSimulator()
    e_mint = sim.mint("alice", "USDC", 250.0)
    e_xfer = sim.shielded_transfer("alice", "bob", "USDC", 100.0)
    e_burn = sim.burn("bob", "USDC", 40.0)
    snap = sim.snapshot()

    sample_perspectives = {
        "MINT": build_three_perspectives(e_mint, snap),
        "TRANSFER": build_three_perspectives(e_xfer, snap),
        "BURN": build_three_perspectives(e_burn, snap),
    }

    manifest: dict[str, Any] = {
        "project": "AnomaPay Privacy Lab",
        "version": "0.1.0",
        "simulation_disclaimer": (
            "Educational Simulation ($0.00): Interactive AnomaPay Resource Machine & Privacy Visibility "
            "explorer. Zero wallet connection, zero mainnet gas, zero fabricated tx hashes."
        ),
        "track": "BNB Privacy Hackathon — AnomaPay: Onchain Privacy Made Easy ($10,000 USD)",
        "fetched_at_utc": evidence.get("fetched_at_utc"),
        "official_sources": evidence.get("sources", []),
        "github_anoma_org": evidence.get("github_anoma_org", {}),
        "mechanism_mapping": evidence.get("mechanism_mapping", []),
        "curriculum": get_curriculum_bundle(),
        "reference_walkthrough": {
            "events": [e_mint, e_xfer, e_burn],
            "final_snapshot": snap,
            "perspectives_by_op": sample_perspectives,
        },
    }
    manifest["manifest_sha256"] = compute_sha256_hex(
        {
            "project": manifest["project"],
            "fetched_at_utc": manifest["fetched_at_utc"],
            "official_sources": manifest["official_sources"],
            "reference_walkthrough": manifest["reference_walkthrough"],
        }
    )
    return manifest


def write_docs_manifest(root: Path, *, refresh_sources: bool = False) -> Path:
    evidence_path = root / "evidence" / "official_sources.json"
    manifest = build_lab_manifest(evidence_path, refresh_sources=refresh_sources)
    out = root / "docs" / "lab_manifest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out
