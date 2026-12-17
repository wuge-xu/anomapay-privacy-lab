import test from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const E = require("../docs/lab_engine.js");

test("JS engine executes Mint -> Transfer -> Burn and preserves supply conservation", async () => {
  const sim = new E.AnomaPaySimulator();
  await sim.initKeyrings();
  await sim.mint("alice", "USDC", 250);
  const xfer = await sim.shieldedTransfer("alice", "bob", "USDC", 100);
  await sim.burn("bob", "USDC", 40);

  const snap = sim.snapshot();
  assert.equal(snap.invariants.conserved, true);
  assert.equal(snap.invariants.tokens.USDC.shielded_pool_tvl, 210);
  assert.equal(snap.users.alice.shielded.USDC, 150);
  assert.equal(snap.users.bob.shielded.USDC, 60);
  assert.equal(snap.users.bob.transparent.USDC, 290);

  const persp = await E.buildThreePerspectives(xfer, snap);
  assert.equal(persp.perspectives.public_observer.knows_sender_identity, false);
  assert.equal(persp.perspectives.public_observer.knows_exact_amount, false);
  assert.equal(persp.receipt_sha256.length, 64);
});

test("JS engine WebCrypto SHA-256 matches Python manifest digest byte-for-byte", async () => {
  const manifestPath = path.resolve(__dirname, "../docs/lab_manifest.json");
  const m = JSON.parse(fs.readFileSync(manifestPath, "utf-8"));
  const computed = await E.webCryptoSha256Hex({
    project: m.project,
    fetched_at_utc: m.fetched_at_utc,
    official_sources: m.official_sources,
    reference_walkthrough: m.reference_walkthrough,
  });
  assert.equal(computed, m.manifest_sha256);
});

test("JS engine blocks overspend and double-spend nullifiers", async () => {
  const sim = new E.AnomaPaySimulator();
  await sim.initKeyrings();
  await assert.rejects(() => sim.mint("alice", "USDC", 99999), /Insufficient transparent/);
  await sim.mint("alice", "USDC", 50);
  const rid = sim.resources[0].resource_id;
  await sim.consumeSpecificResource(rid);
  await assert.rejects(() => sim.consumeSpecificResource(rid), /Double-spend blocked/);
});
