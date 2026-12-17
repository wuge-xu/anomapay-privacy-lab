"""CLI entry point for AnomaPay Privacy Lab."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .generator import write_docs_manifest
from .official_sources import fetch_official_sources, save_official_sources
from .simulator import AnomaPayLabSimulator
from .visibility import build_three_perspectives


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AnomaPay Privacy Lab CLI (Educational Simulation)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_fetch = sub.add_parser("fetch-sources", help="Fetch and hash official AnomaPay & HackQuest docs")
    p_fetch.add_argument("--out", default="evidence/official_sources.json")

    p_build = sub.add_parser("build-manifest", help="Build docs/lab_manifest.json from official sources & reference run")
    p_build.add_argument("--root", default=".")
    p_build.add_argument("--refresh-sources", action="store_true")

    p_sim = sub.add_parser("verify-sim", help="Run reference Mint -> Transfer -> Burn simulation & invariant check")
    p_sim.add_argument("--json", action="store_true", dest="as_json")

    args = parser.parse_args(argv)

    if args.command == "fetch-sources":
        data = fetch_official_sources()
        out = Path(args.out)
        save_official_sources(out, data)
        verified_cnt = sum(1 for s in data["sources"] if s.get("verified"))
        print(f"[ok] Saved {out} ({verified_cnt}/{len(data['sources'])} official sources HTTP 200 verified)")
        return 0 if verified_cnt == len(data["sources"]) else 1

    if args.command == "build-manifest":
        out = write_docs_manifest(Path(args.root).resolve(), refresh_sources=args.refresh_sources)
        print(f"[ok] Generated {out}")
        return 0

    if args.command == "verify-sim":
        sim = AnomaPayLabSimulator()
        e1 = sim.mint("alice", "USDC", 250.0)
        e2 = sim.shielded_transfer("alice", "bob", "USDC", 100.0)
        e3 = sim.burn("bob", "USDC", 40.0)
        snap = sim.snapshot()
        persp = build_three_perspectives(e2, snap)
        out = {
            "simulation_mode": "EDUCATIONAL_SIMULATION",
            "events": [e1["event_id"], e2["event_id"], e3["event_id"]],
            "invariants": snap["invariants"],
            "transfer_receipt_sha256": persp["receipt_sha256"],
        }
        print(json.dumps(out, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
