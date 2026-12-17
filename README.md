# AnomaPay Privacy Lab

> **BNB Privacy Hackathon — AnomaPay: Onchain Privacy Made Easy ($10,000 USD Track)**  
> Interactive educational AnomaPay Resource Machine simulator, Three-Perspective Privacy Visibility Explorer, guided 3-step onboarding & quiz, and zero-CDN browser WebCrypto (`crypto.subtle.digest`) verifier.

- **Live App (GitHub Pages)**: `https://wuge-xu.github.io/anomapay-privacy-lab/`
- **Official Sources & Proof Ledger**: `https://wuge-xu.github.io/anomapay-privacy-lab/proof.html`
- **Manifest JSON**: `https://wuge-xu.github.io/anomapay-privacy-lab/lab_manifest.json`
- **1080p Narrated Demo Video**: `https://wuge-xu.github.io/anomapay-privacy-lab/demo/anomapay-privacy-lab-demo.mp4`

> **Educational Simulation Notice (`$0.00`)**: All balances, commitments, nullifiers, and shielded pool transfers in this application are deterministic **Educational Simulations** designed for privacy education and user onboarding. This project never asks for wallet connections, never signs mainnet transactions, never reads private keys, and never fabricates on-chain transaction hashes.

---

## 1. Core Features

1. **Interactive Payment Simulator (`Mint` / `Shielded Transfer` / `Burn`)**
   - Models Transparent EVM balances (`USDC`, `USDT`, `BNB` on simulated BNB Smart Chain) alongside Anoma Resource Machine (ARM) encrypted shielded notes.
   - Enforces strict supply conservation (`sum(Transparent) + sum(Unspent Shielded) === Initial Supply`) across every state transition.
   - Includes fail-closed guards against invalid inputs, over-spending, self-transfers, and nullifier double-spends, plus one-click **Reset Demo**.

2. **Three-Perspective Privacy Visibility Explorer**
   - Lets users configure an operation, token, amount, and participants, then inspect an SVG architecture diagram alongside side-by-side cards for:
     - **Sender View**
     - **Recipient View**
     - **Public On-Chain Observer View**
   - Computes deterministic `window.crypto.subtle.digest('SHA-256', ...)` receipts (`WEBCRYPTO SHA-256 VERIFIED`) and honestly discloses AnomaPay's documented trust boundaries (public EVM addresses on `Mint`/`Burn` via Permit2/Forwarder, and temporary witness visibility at the Proving Service without spend authority).

3. **Guided Onboarding & Knowledge Quiz**
   - 3-step beginner walkthrough covering Transparent vs. Shielded Pools, ARM Resources & Nullifiers, and AnomaPay's Four-Key `UserKeyring` hierarchy (`authority`, `nullifier`, `encryption`, `discovery` + `Pay Address`).
   - 5-question interactive quiz with instant feedback and direct links to official AnomaPay documentation.

4. **Official Documentation Evidence (`evidence/official_sources.json`)**
   - Captures HTTP 200 status and SHA-256 digests of 7 official AnomaPay & HackQuest pages plus `github.com/anoma` public repository metadata, verified in-browser via WebCrypto on `proof.html`.

---

## 2. Screenshots & Demo Video

- **Demo Video (`1920x1080` H.264/AAC)**: [`docs/demo/anomapay-privacy-lab-demo.mp4`](docs/demo/anomapay-privacy-lab-demo.mp4)

![Interactive Payment Simulator](docs/demo/simulator_top.png)
![Three-Perspective Privacy Visibility Explorer](docs/demo/visibility_explorer.png)
![Guided Onboarding and Knowledge Quiz](docs/demo/onboarding_quiz.png)
![Official Sources and Verification Ledger](docs/demo/proof_ledger.png)

---

## 3. Quickstart (Offline-Ready, Zero External CDNs, `$0.00`)

```bash
# 1. Run Python offline unit tests (17/17 tests)
PYTHONPATH=src python -m pytest tests -v

# 2. Run Node.js WebCrypto & JS engine parity tests (3/3 tests)
node --test tests/test_js_engine.mjs

# 3. Verify reference Mint -> Transfer -> Burn simulation via CLI
PYTHONPATH=src python -m anomapay_privacy_lab verify-sim

# 4. Serve static zero-CDN web app locally
python -m http.server 8080 --directory docs
# Open http://127.0.0.1:8080/index.html
```

---

## 4. Repository Layout

- `src/anomapay_privacy_lab/simulator.py` — Deterministic ARM Resource & Shielded Pool state machine with conservation & nullifier invariants
- `src/anomapay_privacy_lab/visibility.py` — Three-Perspective visibility matrix & canonical SHA-256 receipt builder
- `src/anomapay_privacy_lab/official_sources.py` — Read-only HTTPS fetcher, SHA-256 digester, and official mechanism mapping table
- `src/anomapay_privacy_lab/curriculum.py` — 3-step onboarding walkthrough & 5-question quiz
- `docs/index.html`, `docs/proof.html`, `docs/lab_engine.js`, `docs/lab_manifest.json` — Zero-CDN offline-capable static web application
- `evidence/official_sources.json` — Verified HTTP 200 & SHA-256 official source snapshots
- `tests/` — Python (`pytest`) & Node.js (`node --test`) automated verification suites

## License

MIT License — see [LICENSE](LICENSE).
