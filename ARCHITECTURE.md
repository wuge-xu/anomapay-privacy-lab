# Architecture — AnomaPay Privacy Lab

> **Mode**: `EDUCATIONAL_SIMULATION` (`$0.00` spent, zero wallet connection, zero mainnet gas, zero fabricated tx hashes).

## 1. Protocol Mapping (`docs.anoma.net` -> Privacy Lab)

AnomaPay Privacy Lab models the exact conceptual primitives documented in the [AnomaPay Introduction](https://docs.anoma.net/anoma-pay-introduction), [Anoma App SDK Overview](https://docs.anoma.net/sdk-overview), [Key Management](https://docs.anoma.net/key-management), [Resources](https://docs.anoma.net/resources), [Transfers](https://docs.anoma.net/transfers), and [Privacy Guarantees](https://docs.anoma.net/anoma-pay-privacy-guarantees):

1. **Anoma Protocol Adapter & Forwarder Model**:
   - On EVM chains (including BNB Smart Chain), the Protocol Adapter anchors shielded liquidity via Forwarder contracts and Permit2 deposits.
   - In the simulator (`AnomaPayLabSimulator`), `pool_tvl_cents(token)` tracks total shielded liquidity per token while keeping internal resource ownership encrypted/private.

2. **Anoma Resource Machine (ARM) Notes & Nullifiers**:
   - Value inside the shielded pool is stored as discrete immutable `ShieldedResource` objects (`resource_id`, `owner`, `token`, `amount_cents`, `nonce`, `cnk`, `commitment_sha256`, `encrypted_blob_preview`, `status`).
   - Spending a resource invokes `consume_specific_resource()`, deriving a deterministic `nullifier_sha256` from the commitment, `cnk`, and `nonce`, and inserting it into `spent_nullifiers`.
   - Attempting to spend the same resource twice raises `NullifierAlreadySpentError` fail-closed.

3. **Three Operations & Supply Conservation**:
   - `mint(user, token, amount)`: Moves transparent EVM funds into a new shielded resource. Total supply across `transparent + shielded` stays strictly invariant.
   - `shielded_transfer(sender, recipient, token, amount)`: Consumes sender resource(s), creates recipient resource + optional sender change resource. **Shielded Pool TVL stays unchanged.**
   - `burn(user, token, amount, destination_evm)`: Consumes shielded resource(s), optionally creates change resource, credits transparent EVM balance.

4. **Cross-Language Canonical SHA-256 Parity**:
   - Both Python (`src/anomapay_privacy_lab/visibility.py`) and Browser/Node.js (`docs/lab_engine.js`) implement identical canonical JSON serialization (sorted keys, compact separators, normalized whole-number floats) and SHA-256 hashing (`hashlib.sha256` in Python, `crypto.subtle.digest('SHA-256', ...)` in Browser/Node).
   - Verified byte-for-byte via `tests/test_js_engine.mjs`.
