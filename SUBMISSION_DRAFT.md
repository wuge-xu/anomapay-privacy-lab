# BNB Privacy Hackathon Submission Draft — AnomaPay: Onchain Privacy Made Easy (`HackQuest`)

> **Event**: BNB Privacy Hackathon ($65,000 USD Total Pool)  
> **Target Track**: **AnomaPay — Onchain Privacy Made Easy** ($10,000 USD Pool)  
> **HackQuest URL**: `https://www.hackquest.io/hackathons/BNB-Privacy-Hackathon`  
> **Deadline**: `2027-01-16 07:59 CST` (`2027-01-15 23:59 UTC`)  
> **Spend / Principal Used**: `$0.00` (Educational Simulation + read-only official doc SHA-256 verification)  
> **Eligibility Status**: `eligibility_status: UNCONFIRMED — 提报前人工核验中国个人领奖条款` (Verify mainland China individual payout / KYC eligibility before final submission)

---

## 1. 4 Core HackQuest Submission Links

1. **Project Codebase (GitHub Repository, `main`)**: `https://github.com/wuge-xu/anomapay-privacy-lab`
2. **App Website (GitHub Pages, `main /docs`)**: `https://wuge-xu.github.io/anomapay-privacy-lab/` *(Proof Ledger: `https://wuge-xu.github.io/anomapay-privacy-lab/proof.html` | Manifest JSON: `https://wuge-xu.github.io/anomapay-privacy-lab/lab_manifest.json`)*
3. **Video Pitch (1080p H.264/AAC Narrated MP4)**:
   - GitHub Pages Direct MP4: `https://wuge-xu.github.io/anomapay-privacy-lab/demo/anomapay-privacy-lab-demo.mp4`
   - GitHub Repo Blob: `https://github.com/wuge-xu/anomapay-privacy-lab/blob/main/docs/demo/anomapay-privacy-lab-demo.mp4`
   - Local Path: `workspace/hackathon_mvps/bnb_privacy_anomapay/docs/demo/anomapay-privacy-lab-demo.mp4`
4. **X (Twitter) Post**: *(Publish English draft from Section 4 below & paste live X URL at HackQuest submission)*

---

## 2. Judging Criteria Alignment

### AnomaPay Integration or Use
- Directly grounded in `docs.anoma.net/anoma-pay-introduction`, `docs.anoma.net/sdk-overview`, `docs.anoma.net/key-management`, `docs.anoma.net/resources`, `docs.anoma.net/transfers`, and `docs.anoma.net/anoma-pay-privacy-guarantees` (7/7 official docs HTTP 200 & SHA-256 verified in `evidence/official_sources.json`).
- Helps new BNB Smart Chain users adopt AnomaPay by making Shielded Pools, ARM encrypted resources, nullifiers, and the 4-key `UserKeyring` (`authority`, `nullifier`, `encryption`, `discovery`) concrete and interactive.

### Real User Value
- Answers the #1 question first-time privacy users ask: *"Who can actually see my address, token, and balance when I Mint, Shielded-Transfer, or Burn?"*
- Shows honest privacy boundaries without hype: internal shielded transfers hide sender, recipient, and amount on-chain, while `Mint` / `Burn` touch public EVM addresses and the Proving Service temporarily sees witness metadata without spend authority.

### Ease of Use
- Zero-CDN, offline-ready single-page workbench with three clear tabs (**Interactive Payment Simulator**, **Three-Perspective Privacy Explorer**, **Guided Onboarding & Quiz**), one-click 3-step demo, fail-closed guard demos, and **Reset Demo**.

### Quality of the Result
- `17/17` offline `pytest` tests + `3/3` `node --test` WebCrypto parity tests (`20/20` passing), `0` leaks (`leak_guard.py`), `0` browser console/page errors in headless Chrome `1440x900`, and a narrated 1080p demo MP4.

---

## 3. Copy-Paste Fields — HackQuest (`https://www.hackquest.io/hackathons/BNB-Privacy-Hackathon`)

- **Project Name**: `AnomaPay Privacy Lab`
- **Tagline**: `Interactive educational simulator, three-perspective privacy visibility explorer & WebCrypto verifier for AnomaPay on BNB Chain.`
- **Track**: `AnomaPay — Onchain Privacy Made Easy ($10,000)`
- **GitHub Repository URL**: `https://github.com/wuge-xu/anomapay-privacy-lab`
- **Live App / Website URL**: `https://wuge-xu.github.io/anomapay-privacy-lab/`
- **Demo Video URL**: `https://wuge-xu.github.io/anomapay-privacy-lab/demo/anomapay-privacy-lab-demo.mp4`
- **Description**:
  > `AnomaPay Privacy Lab` is an offline-ready, zero-CDN educational workbench built for the BNB Privacy Hackathon (`AnomaPay: Onchain Privacy Made Easy` track). Designed for first-time privacy payment users on BNB Smart Chain, it pairs an interactive **Mint / Shielded Transfer / Burn Payment Simulator** (enforcing strict supply conservation and nullifier double-spend guards) with a **Three-Perspective Privacy Visibility Explorer** that contrasts **Sender**, **Recipient**, and **Public Observer** views alongside an inline SVG flow diagram and live browser WebCrypto (`crypto.subtle.digest`) SHA-256 receipt verification. It also includes a 3-step guided onboarding walkthrough, an interactive 5-question quiz, and a SHA-256 verified Official Sources Proof Ledger anchored to `docs.anoma.net` (explicitly labeled as an Educational Simulation requiring zero wallets or gas).

---

## 4. English X (Twitter) Post Draft

```text
Built AnomaPay Privacy Lab for the @BNBCHAIN Privacy Hackathon (@anoma AnomaPay track)!

New to shielded payments on BNB Smart Chain? Explore how @AnomaPay works without connecting a wallet:
- Interactive Mint / Shielded Transfer / Burn simulator with conservation & nullifier guards
- Three-Perspective Privacy Explorer: Sender vs. Recipient vs. Public Observer
- Guided 3-step onboarding, interactive quiz & browser WebCrypto SHA-256 verification

Live App: https://wuge-xu.github.io/anomapay-privacy-lab/
Repo: https://github.com/wuge-xu/anomapay-privacy-lab

#BNBChain #AnomaPay #Privacy #Web3 #Hackathon
```
