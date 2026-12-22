# PR31 — The Bridge Curse: Road to Salvation

Status: experiment planned; investigation not started.

## Scope
- Game: The Bridge Curse: Road to Salvation
- Reported package size: approximately 1.90 GB total (base approximately 1.6 GB + update v1.6.0.1 approximately 308 MB).
- Purpose: establish an isolated, evidence-based compatibility investigation for this game.

## Investigation status
No game files have been inventoried or analyzed yet. No compatibility claims, code changes, patches, or test results are asserted by this planning commit.

## Planned evidence collection
1. Record exact game build/version and available package metadata.
2. Inventory supplied game files and record sizes and SHA-256 hashes.
3. Identify relevant container, executable, asset, shader, and compression formats from evidence.
4. Trace only confirmed compatibility issues and their runtime evidence.
5. Run controlled tests and record device, build, logs, and outcomes.

## Guardrails
- Keep this experiment isolated from PR20 and PR27.
- Do not merge while the investigation is incomplete.
- Keep this pull request in Draft until evidence review and validation are complete.
- Separate confirmed facts from hypotheses; do not introduce speculative patches.
