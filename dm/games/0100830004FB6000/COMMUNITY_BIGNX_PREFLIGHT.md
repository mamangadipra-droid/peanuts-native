# LANoireNX community BIG.NX preflight

This is a read-only compatibility audit for the table convention documented by
[masagrator/LANoireNX](https://github.com/masagrator/LANoireNX). It is not an
extractor, decoder, decompressor, or packer.

The inspected upstream `bignx.unpack.py` reads the final little-endian u32,
walks 0x14-byte records according to sidecar row count, interprets the first
u32 as a 0x10-byte page offset, then writes member files. Its README describes
Python 2-era / NumPy tooling and lists `props.big.nx` among tested archives,
but not `populated.bd.big.nx`.

## Safe trial

Run the preflight first against `props.big.nx` and its matching original
sidecar. Do not execute upstream `bignx.unpack.py` or `bignx.pack.py`.
Then use the same preflight against `populated.bd.big.nx` for comparison.

The script checks all non-empty sidecar rows, unique sorted offsets, trailer
bounds, candidate table bounds, every packed payload extent, sidecar offset
agreement, payload overlaps, and intersections with the candidate table.
It writes no member data and never mutates archive or sidecar inputs. An
optional JSON report is the only output file it may create.

## Termux

```sh
cd "$HOME/peanuts-native" || exit 1
python -m py_compile scripts/la_noire_community_bignx_preflight.py
python -m unittest -v dm.tools.tests.test_la_noire_community_bignx_preflight

# Search likely Termux and shared-download roots. This is read-only; no file is copied or changed.
find "$HOME" "$HOME/storage/downloads" -type f \\( -name 'props.big.nx' -o -name 'props.big.nx.offsets.txt' \\) -print 2>/dev/null

# If the pair is found, confirm the archive and sidecar belong together before preflight.

  "$HOME/la-noire-work/props.big.nx" \
  --sidecar "$HOME/la-noire-work/props.big.nx.offsets.txt" \
  --show 12 --require-all-matches \
  --json "$HOME/la-noire-work/props-community-preflight.json"

python scripts/la_noire_community_bignx_preflight.py \
  "$HOME/la-noire-work/populated-bd/extracted/populated.bd.big.nx" \
  --sidecar "$HOME/la-noire-dump-package/populated.bd.big.nx.offsets.txt" \
  --show 12 \
  --json "$HOME/la-noire-work/populated-bd-community-preflight.json"
```

The user has now run the positive-control-style preflight on the original ROMFS `cases.big.nx` pair. Their report showed 73/73 sidecar offset matches, zero invalid payload ranges, zero overlaps, and zero candidate-table intersections. See research log §142 for archive and sidecar SHA-256 values and the evidence limits.

A successful `cases.big.nx` result does not establish compatibility for `props.big.nx` or `populated.bd.big.nx`; keep each archive family separate. In particular, `populated.bd.big.nx` remains rejected by this candidate convention. If the target fails or mismatches, retain
that as evidence of a distinct index layout. Do not force extraction or infer
that the archive is corrupt.

All L.A. Noire work remains in PR #20. The original archives, sidecars, main
APK, Persona 5 Strikers profile/assets, release-title list, and known-good
profiles remain unchanged.

## Latest user-run controls (2026-12-10)

The user ran the current preflight against both original ROMFS control pairs with `--require-all-matches`:

- `cases.big.nx`: 73/73 offsets match; 0 invalid payload ranges, 0 overlaps, 0 table intersections; archive SHA-256 `e8117b08a230ad1fcbe02b3c51e6305654786f3cabd32b62eace0b5e217a64a6`; sidecar SHA-256 `da2e0466f4a2e5169f9384c4256b820747965f45b33a1f12294055cabe605fba`.
- `props.big.nx`: 5,606/5,606 offsets match; 0 invalid payload ranges, 0 overlaps, 0 table intersections; archive SHA-256 `b595141ac41dc33d99979803f09fb6a1cd5c0c5f710aeeaeac21b3a616dbe02e`; sidecar SHA-256 `5b37e13da39bf87adebddeab997eab1029da99798328ec27664e84e6c06f8611`.

Both were read-only metadata preflights with no extraction/decompression. See research log §144 for report hashes and details. This validates the candidate outer table convention only on these two controls; it does not validate codec/decompression or apply to `populated.bd.big.nx`.

Next milestone: use the metadata-only candidate 0x14 footer-table reader with synthetic tests and immutable manifest output; it does not assert the archive header family. PTM v7 remains separate.
