# PR37 — The Bridge Curse: Road to Salvation

Status: experiment planned; investigation not started.

## Scope
- Game: The Bridge Curse: Road to Salvation
- Purpose: establish an isolated, evidence-based Android compatibility investigation.
- Starting point: current repository `main`.

## Investigation status
No game package or runtime evidence has been inspected in this PR yet. No compatibility claims, code changes, patches, or test results are asserted by this planning commit.

## Planned evidence collection
1. Record the exact game edition, build/version, title ID (if applicable), package metadata, and update level.
2. Inventory only user-provided game/package files; record file sizes and SHA-256 hashes.
3. Identify container, executable, asset, shader, and compression formats from verifiable signatures and structure.
4. Map relevant loader/runtime paths in Peanuts Native using source evidence.
5. Run controlled tests and preserve device, OS, GPU/driver, app build, logs, reproduction steps, and outcomes.
6. Separate confirmed facts, hypotheses, blockers, and next experiments.

## Guardrails
- Keep this experiment isolated from PR20, PR27, and unrelated pull requests.
- Do not merge while the investigation is incomplete.
- Keep this pull request in Draft until evidence review and validation are complete.
- Do not upload proprietary game assets, APKs, or copyrighted libraries to the repository.
- Do not introduce speculative compatibility patches.
- Any eventual code change must be minimal, evidence-backed, and covered by relevant tests.

## Initial evidence ledger

| Item | Status |
|---|---|
| Exact game build/version | Not yet verified |
| Package/file inventory | Not yet collected |
| SHA-256 manifest | Not yet collected |
| Format identification | Not yet performed |
| Runtime compatibility | Not yet tested |
| Code changes | None |

This document establishes the experiment only; it does not claim that the game is supported or playable.
