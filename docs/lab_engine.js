/**
 * AnomaPay Privacy Lab — Shared Educational Simulation Engine (Browser + Node.js UMD)
 * Strictly Educational Simulation ($0.00): zero wallet connection, zero mainnet gas, zero external CDNs.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.AnomaPayLabEngine = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const SUPPORTED_TOKENS = {
    USDC: { symbol: "USDC", decimals: 2, chain: "BNB Smart Chain (Simulated)" },
    USDT: { symbol: "USDT", decimals: 2, chain: "BNB Smart Chain (Simulated)" },
    BNB: { symbol: "BNB", decimals: 2, chain: "BNB Smart Chain (Simulated)" },
  };

  const DEFAULT_USERS = {
    alice: {
      id: "alice",
      displayName: "Alice (Sender)",
      evmAddress: "0xA11CE00000000000000000000000000000000001",
      transparent: { USDC: 1000.0, USDT: 500.0, BNB: 10.0 },
    },
    bob: {
      id: "bob",
      displayName: "Bob (Recipient)",
      evmAddress: "0xB0B0000000000000000000000000000000000002",
      transparent: { USDC: 250.0, USDT: 100.0, BNB: 2.0 },
    },
    carol: {
      id: "carol",
      displayName: "Carol (Peer)",
      evmAddress: "0xCA20100000000000000000000000000000000003",
      transparent: { USDC: 300.0, USDT: 200.0, BNB: 3.0 },
    },
  };

  function sortKeysDeep(value) {
    if (Array.isArray(value)) {
      return value.map(sortKeysDeep);
    }
    if (value !== null && typeof value === "object") {
      const sorted = {};
      for (const key of Object.keys(value).sort()) {
        sorted[key] = sortKeysDeep(value[key]);
      }
      return sorted;
    }
    return value;
  }

  function canonicalJson(obj) {
    return JSON.stringify(sortKeysDeep(obj));
  }

  async function webCryptoSha256Hex(input) {
    const text = typeof input === "string" ? input : canonicalJson(input);
    const subtle =
      (typeof globalThis !== "undefined" && globalThis.crypto && globalThis.crypto.subtle) || null;
    if (!subtle) {
      throw new Error("WebCrypto crypto.subtle is unavailable in this environment.");
    }
    const bytes = new TextEncoder().encode(text);
    const digest = await subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(digest))
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
  }

  function toCents(amount) {
    if (typeof amount !== "number" || !Number.isFinite(amount)) {
      throw new Error("Amount must be a finite positive number.");
    }
    if (amount <= 0) {
      throw new Error("Amount must be strictly greater than zero.");
    }
    const cents = Math.round(amount * 100);
    if (cents <= 0) {
      throw new Error("Amount must be at least 0.01 units.");
    }
    if (Math.abs(amount * 100 - cents) > 1e-6) {
      throw new Error("Amount supports at most 2 decimal places in this simulation.");
    }
    return cents;
  }

  function fromCents(cents) {
    return Math.round(cents) / 100;
  }

  class AnomaPaySimulator {
    constructor() {
      this.resetSync();
    }

    resetSync() {
      this.users = {};
      this.keyrings = {};
      this.resources = [];
      this.spentNullifiers = new Set();
      this.events = [];
      this.stepCounter = 0;
      this.initialTotalCents = { USDC: 0, USDT: 0, BNB: 0 };

      for (const [uid, profile] of Object.entries(DEFAULT_USERS)) {
        const transparentCents = {};
        for (const [tok, val] of Object.entries(profile.transparent)) {
          const c = toCents(val);
          transparentCents[tok] = c;
          this.initialTotalCents[tok] += c;
        }
        this.users[uid] = {
          id: uid,
          displayName: profile.displayName,
          evmAddress: profile.evmAddress,
          transparentCents,
        };
        this.keyrings[uid] = {
          userId: uid,
          payAddress: `anomapay1sim_${uid}_4key_bundle`,
          cnkPreview: `cnk_${uid}_sha256`,
        };
      }
      this.verifyInvariants();
    }

    async initKeyrings() {
      for (const uid of Object.keys(this.users)) {
        const auth = "02" + (await webCryptoSha256Hex(`AUTH_PUB_SIM:${uid}`)).slice(0, 64);
        const cnk = await webCryptoSha256Hex(`CNK_SIM:${uid}`);
        const enc = "03" + (await webCryptoSha256Hex(`ENC_PUB_SIM:${uid}`)).slice(0, 64);
        const disc = "02" + (await webCryptoSha256Hex(`DISC_PUB_SIM:${uid}`)).slice(0, 64);
        const payHash = await webCryptoSha256Hex(`PAY_ADDR_SIM:${auth}:${cnk}:${enc}:${disc}`);
        this.keyrings[uid] = {
          userId: uid,
          authorityPub: auth,
          nullifierCnk: cnk,
          encryptionPub: enc,
          discoveryPub: disc,
          payAddress: "anomapay1sim_" + payHash.slice(0, 36),
        };
      }
    }

    _validateUserToken(userId, token) {
      if (!this.users[userId]) {
        throw new Error(`Unknown participant: ${userId}`);
      }
      if (!SUPPORTED_TOKENS[token]) {
        throw new Error(`Unsupported token: ${token}`);
      }
    }

    async _createResource(owner, token, amountCents) {
      this.stepCounter += 1;
      const seq = this.resources.length + 1;
      const nonce = (await webCryptoSha256Hex(`NONCE_SIM:${this.stepCounter}:${seq}:${owner}:${token}:${amountCents}`)).slice(0, 24);
      const cnk = this.keyrings[owner].nullifierCnk || this.keyrings[owner].cnkPreview;
      const commitment = await webCryptoSha256Hex(`ARM_COMMITMENT_V1:${owner}|${token}|${amountCents}|${nonce}|${cnk}`);
      const ciphertext = "0x" + (await webCryptoSha256Hex(`ARM_CIPHERTEXT_V1:${commitment}:${nonce}`)).slice(0, 48);
      const res = {
        resource_id: `res-${String(seq).padStart(4, "0")}`,
        owner,
        token,
        amount: fromCents(amountCents),
        amount_cents: amountCents,
        nonce,
        cnk,
        commitment_sha256: commitment,
        encrypted_blob_preview: ciphertext,
        status: "UNSPENT",
        nullifier_sha256: null,
        created_at_step: this.stepCounter,
        spent_at_step: null,
      };
      this.resources.push(res);
      return res;
    }

    async consumeSpecificResource(resourceId) {
      const target = this.resources.find((r) => r.resource_id === resourceId);
      if (!target) {
        throw new Error(`Resource not found: ${resourceId}`);
      }
      const nullifier = await webCryptoSha256Hex(
        `ARM_NULLIFIER_V1:${target.commitment_sha256}|${target.cnk}|${target.nonce}`
      );
      if (target.status === "SPENT" || this.spentNullifiers.has(nullifier)) {
        throw new Error(
          `Double-spend blocked: nullifier ${nullifier.slice(0, 16)}... for ${resourceId} is already spent.`
        );
      }
      target.status = "SPENT";
      target.nullifier_sha256 = nullifier;
      target.spent_at_step = this.stepCounter;
      this.spentNullifiers.add(nullifier);
      return nullifier;
    }

    async _consumeUserResources(owner, token, amountCents) {
      const unspent = this.resources.filter(
        (r) => r.owner === owner && r.token === token && r.status === "UNSPENT"
      );
      const available = unspent.reduce((acc, r) => acc + r.amount_cents, 0);
      if (available < amountCents) {
        throw new Error(
          `Insufficient shielded ${token} balance for ${owner}: requested ${fromCents(amountCents)}, available ${fromCents(available)}.`
        );
      }
      const selected = [];
      let acc = 0;
      for (const res of unspent) {
        selected.push(res);
        acc += res.amount_cents;
        if (acc >= amountCents) break;
      }
      for (const res of selected) {
        await this.consumeSpecificResource(res.resource_id);
      }
      return { selected, changeCents: acc - amountCents };
    }

    async mint(userId, token, amount) {
      this._validateUserToken(userId, token);
      if (!this.keyrings[userId].nullifierCnk) {
        await this.initKeyrings();
      }
      const amountCents = toCents(amount);
      const user = this.users[userId];
      const avail = user.transparentCents[token];
      if (avail < amountCents) {
        throw new Error(
          `Insufficient transparent ${token} balance for ${userId}: requested ${fromCents(amountCents)}, available ${fromCents(avail)}.`
        );
      }
      user.transparentCents[token] = avail - amountCents;
      const created = await this._createResource(userId, token, amountCents);
      const event = {
        event_id: `evt-${String(this.events.length + 1).padStart(4, "0")}`,
        operation: "MINT",
        simulation_label: "EDUCATIONAL_SIMULATION",
        token,
        amount: fromCents(amountCents),
        amount_cents: amountCents,
        actor: userId,
        recipient: userId,
        evm_source: user.evmAddress,
        evm_destination: null,
        consumed_resources: [],
        nullifiers: [],
        created_resources: [{ ...created }],
        pool_tvl_after: fromCents(this.poolTvlCents(token)),
        conservation_ok: true,
      };
      this.events.push(event);
      this.verifyInvariants();
      return event;
    }

    async shieldedTransfer(senderId, recipientId, token, amount) {
      this._validateUserToken(senderId, token);
      this._validateUserToken(recipientId, token);
      if (senderId === recipientId) {
        throw new Error("Sender and recipient must be distinct participants.");
      }
      if (!this.keyrings[senderId].nullifierCnk) {
        await this.initKeyrings();
      }
      const amountCents = toCents(amount);
      const { selected, changeCents } = await this._consumeUserResources(senderId, token, amountCents);
      const createdList = [await this._createResource(recipientId, token, amountCents)];
      if (changeCents > 0) {
        createdList.push(await this._createResource(senderId, token, changeCents));
      }
      const event = {
        event_id: `evt-${String(this.events.length + 1).padStart(4, "0")}`,
        operation: "TRANSFER",
        simulation_label: "EDUCATIONAL_SIMULATION",
        token,
        amount: fromCents(amountCents),
        amount_cents: amountCents,
        actor: senderId,
        recipient: recipientId,
        evm_source: null,
        evm_destination: null,
        consumed_resources: selected.map((r) => ({ ...r })),
        nullifiers: selected.map((r) => r.nullifier_sha256),
        created_resources: createdList.map((r) => ({ ...r })),
        pool_tvl_after: fromCents(this.poolTvlCents(token)),
        conservation_ok: true,
      };
      this.events.push(event);
      this.verifyInvariants();
      return event;
    }

    async burn(userId, token, amount, destinationEvm) {
      this._validateUserToken(userId, token);
      if (!this.keyrings[userId].nullifierCnk) {
        await this.initKeyrings();
      }
      const amountCents = toCents(amount);
      const { selected, changeCents } = await this._consumeUserResources(userId, token, amountCents);
      const createdList = [];
      if (changeCents > 0) {
        createdList.push(await this._createResource(userId, token, changeCents));
      }
      const user = this.users[userId];
      user.transparentCents[token] += amountCents;
      const destAddr = destinationEvm || user.evmAddress;
      const event = {
        event_id: `evt-${String(this.events.length + 1).padStart(4, "0")}`,
        operation: "BURN",
        simulation_label: "EDUCATIONAL_SIMULATION",
        token,
        amount: fromCents(amountCents),
        amount_cents: amountCents,
        actor: userId,
        recipient: userId,
        evm_source: null,
        evm_destination: destAddr,
        consumed_resources: selected.map((r) => ({ ...r })),
        nullifiers: selected.map((r) => r.nullifier_sha256),
        created_resources: createdList.map((r) => ({ ...r })),
        pool_tvl_after: fromCents(this.poolTvlCents(token)),
        conservation_ok: true,
      };
      this.events.push(event);
      this.verifyInvariants();
      return event;
    }

    userShieldedCents(userId, token) {
      return this.resources
        .filter((r) => r.owner === userId && r.token === token && r.status === "UNSPENT")
        .reduce((acc, r) => acc + r.amount_cents, 0);
    }

    poolTvlCents(token) {
      return this.resources
        .filter((r) => r.token === token && r.status === "UNSPENT")
        .reduce((acc, r) => acc + r.amount_cents, 0);
    }

    verifyInvariants() {
      const seenNullifiers = new Set();
      for (const res of this.resources) {
        if (!this.users[res.owner]) {
          throw new Error(`Invariant violation: unknown owner ${res.owner}`);
        }
        if (res.amount_cents <= 0) {
          throw new Error(`Invariant violation: non-positive resource ${res.resource_id}`);
        }
        if (res.status === "SPENT") {
          if (!res.nullifier_sha256) {
            throw new Error(`Invariant violation: spent resource ${res.resource_id} missing nullifier`);
          }
          if (seenNullifiers.has(res.nullifier_sha256)) {
            throw new Error(`Invariant violation: duplicate nullifier ${res.nullifier_sha256}`);
          }
          seenNullifiers.add(res.nullifier_sha256);
        }
      }
      if (seenNullifiers.size !== this.spentNullifiers.size) {
        throw new Error("Invariant violation: nullifier index mismatch.");
      }

      const tokensSummary = {};
      for (const [tok, initialCents] of Object.entries(this.initialTotalCents)) {
        const transparentSum = Object.values(this.users).reduce(
          (acc, u) => acc + u.transparentCents[tok],
          0
        );
        const shieldedSum = this.poolTvlCents(tok);
        if (transparentSum + shieldedSum !== initialCents) {
          throw new Error(
            `Conservation broken for ${tok}: ${transparentSum} + ${shieldedSum} !== ${initialCents}`
          );
        }
        tokensSummary[tok] = {
          initial_supply: fromCents(initialCents),
          transparent_total: fromCents(transparentSum),
          shielded_pool_tvl: fromCents(shieldedSum),
          conserved: true,
        };
      }
      return {
        conserved: true,
        nullifiers_unique: true,
        spent_nullifier_count: this.spentNullifiers.size,
        tokens: tokensSummary,
      };
    }

    snapshot() {
      const invariants = this.verifyInvariants();
      const usersView = {};
      for (const [uid, u] of Object.entries(this.users)) {
        const transparent = {};
        const shielded = {};
        for (const tok of Object.keys(SUPPORTED_TOKENS)) {
          transparent[tok] = fromCents(u.transparentCents[tok]);
          shielded[tok] = fromCents(this.userShieldedCents(uid, tok));
        }
        usersView[uid] = {
          id: uid,
          display_name: u.displayName,
          evm_address: u.evmAddress,
          transparent,
          shielded,
          keyring_public: this.keyrings[uid],
        };
      }
      return {
        simulation_mode: "EDUCATIONAL_SIMULATION",
        chain: "BNB Smart Chain (Simulated Anoma Protocol Adapter)",
        users: usersView,
        shielded_pool_tvl: Object.fromEntries(
          Object.keys(SUPPORTED_TOKENS).map((t) => [t, fromCents(this.poolTvlCents(t))])
        ),
        unspent_resources_count: this.resources.filter((r) => r.status === "UNSPENT").length,
        spent_nullifiers_count: this.spentNullifiers.size,
        events_count: this.events.length,
        invariants,
      };
    }
  }

  async function buildThreePerspectives(event, snapshot) {
    const op = event.operation || "TRANSFER";
    const token = event.token || "USDC";
    const amount = event.amount || 0;
    const actor = event.actor || "alice";
    const recipient = event.recipient || "bob";
    const nullifiers = event.nullifiers || [];
    const created = event.created_resources || [];
    const poolTvl = event.pool_tvl_after || 0;
    const commitments = created.map((r) => r.commitment_sha256);
    const ciphertexts = created.map((r) => r.encrypted_blob_preview);

    let senderView, recipientView, publicObserverView;

    if (op === "MINT") {
      senderView = {
        role: "Sender / Depositor",
        actor,
        knows_sender_identity: true,
        knows_recipient_identity: true,
        knows_exact_amount: true,
        knows_token_type: true,
        visible_fields: {
          operation: "MINT (EVM -> Shielded Pool)",
          evm_depositor: event.evm_source,
          token,
          amount,
          new_shielded_commitments: commitments,
          permit2_forwarder_flow: "Signed Permit2 transfer into Anoma Forwarder",
        },
      };
      recipientView = {
        role: "Third-Party Peer",
        actor: "bob (not involved in self-shielding Mint)",
        knows_sender_identity: true,
        knows_recipient_identity: false,
        knows_exact_amount: true,
        knows_token_type: true,
        visible_fields: {
          observation: "Sees public EVM Mint tx into Forwarder, but cannot decrypt Alice's resulting shielded resource.",
          decryptable_resources_for_peer: 0,
        },
      };
      publicObserverView = {
        role: "Public On-Chain Observer (EVM + Protocol Adapter)",
        knows_sender_identity: true,
        knows_recipient_identity: false,
        knows_exact_amount: true,
        knows_token_type: true,
        visible_fields: {
          on_chain_event: "Permit2 Deposit -> Forwarder -> Protocol Adapter Mint",
          public_depositor_evm: event.evm_source,
          public_deposit_amount: `${amount} ${token}`,
          new_commitments: commitments,
          encrypted_resource_blobs: ciphertexts,
          pool_tvl_after: `${poolTvl} ${token}`,
          privacy_note: "Initial shielding (Mint) address & amount are public on EVM; internal transfers are shielded.",
        },
      };
    } else if (op === "BURN") {
      senderView = {
        role: "Sender / Withdrawer",
        actor,
        knows_sender_identity: true,
        knows_recipient_identity: true,
        knows_exact_amount: true,
        knows_token_type: true,
        visible_fields: {
          operation: "BURN (Shielded Pool -> EVM)",
          consumed_nullifiers: nullifiers,
          evm_withdrawal_destination: event.evm_destination,
          token,
          amount,
          change_commitments: commitments,
        },
      };
      recipientView = {
        role: "Third-Party Peer",
        actor: "bob (external peer)",
        knows_sender_identity: false,
        knows_recipient_identity: true,
        knows_exact_amount: true,
        knows_token_type: true,
        visible_fields: {
          observation: "Sees public Burn payout to EVM address, but cannot link it to prior internal shielded transfers.",
        },
      };
      publicObserverView = {
        role: "Public On-Chain Observer (EVM + Protocol Adapter)",
        knows_sender_identity: false,
        knows_recipient_identity: true,
        knows_exact_amount: true,
        knows_token_type: true,
        visible_fields: {
          on_chain_event: "Protocol Adapter Burn -> Forwarder -> EVM Payout",
          spent_nullifiers: nullifiers,
          public_withdrawal_evm: event.evm_destination,
          public_withdrawal_amount: `${amount} ${token}`,
          pool_tvl_after: `${poolTvl} ${token}`,
          privacy_note: "Unshielding (Burn) destination EVM address & amount are public, while internal note lineage remains shielded.",
        },
      };
    } else {
      senderView = {
        role: "Sender",
        actor,
        knows_sender_identity: true,
        knows_recipient_identity: true,
        knows_exact_amount: true,
        knows_token_type: true,
        visible_fields: {
          operation: "SHIELDED TRANSFER (Shielded -> Shielded)",
          recipient_pay_address_user: recipient,
          token,
          amount,
          spent_nullifiers: nullifiers,
          created_commitments: commitments,
        },
      };
      recipientView = {
        role: "Recipient",
        actor: recipient,
        knows_sender_identity: false,
        knows_recipient_identity: true,
        knows_exact_amount: true,
        knows_token_type: true,
        visible_fields: {
          operation: "Discovers incoming encrypted resource via discoveryKeyPair",
          decrypted_token: token,
          decrypted_amount: amount,
          decrypted_commitment: commitments[0] || null,
          sender_other_balances: "HIDDEN (cannot view sender's remaining resources or change note)",
        },
      };
      publicObserverView = {
        role: "Public On-Chain Observer (EVM + Envio Nullifier Indexer)",
        knows_sender_identity: false,
        knows_recipient_identity: false,
        knows_exact_amount: false,
        knows_token_type: false,
        visible_fields: {
          on_chain_event: "Anoma Protocol Adapter Proof Verified (Shielded Transfer)",
          sender: "SHIELDED (Hidden)",
          recipient: "SHIELDED (Hidden)",
          amount: "SHIELDED (Encrypted in ARM Resource)",
          token_type: "SHIELDED (Opaque label_ref inside proof)",
          spent_nullifiers: nullifiers,
          new_commitments: commitments,
          encrypted_resource_blobs: ciphertexts,
          pool_tvl_after: `${poolTvl} ${token} (UNCHANGED by internal transfer)`,
        },
      };
    }

    const perspectives = {
      sender: senderView,
      recipient: recipientView,
      public_observer: publicObserverView,
    };

    const receiptSha256 = await webCryptoSha256Hex({
      event_id: event.event_id,
      operation: op,
      perspectives,
    });

    return {
      event_id: event.event_id,
      operation: op,
      simulation_label: "EDUCATIONAL_SIMULATION",
      perspectives,
      trust_boundary_disclosure: {
        proving_service_note:
          "Per docs.anoma.net/anoma-pay-privacy-guarantees: Proving & Transaction services temporarily receive witness data to generate ZK proofs. Authority & nullifier private keys remain client-side so they cannot steal funds.",
        simulation_disclaimer:
          "Educational Simulation — deterministic local model, zero real ZK proving or mainnet broadcast.",
      },
      snapshot_summary: snapshot ? snapshot.invariants : null,
      receipt_sha256: receiptSha256,
    };
  }

  return {
    SUPPORTED_TOKENS,
    DEFAULT_USERS,
    canonicalJson,
    webCryptoSha256Hex,
    AnomaPaySimulator,
    buildThreePerspectives,
  };
});
