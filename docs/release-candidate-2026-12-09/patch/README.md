# Candidate archive patch — 9 December 2026

Rhys confirms that the synthetic FITS animation sequence executed entirely as
expected on Gallifrey. This completes his reported native sequence check,
alongside the preceding installation/upgrade, shader, renderer, save/reopen and
turntable checks.

He requests applying the tested closing-warning guard to the existing ZIPs
without a full rebuild. The operation retains the unpublished version
`6.0.0-beta.20261209.1` and preserves all originals under `B4/r68` and `R49/r68`.
The new outputs use `../Beta Release Testing/B4/p70/` and `R49/p70/`.

`patch_candidates.py` repacks the existing archives using the established
verified ZIP rewrite helper. The only runtime replacement is
`viewer/__init__.py`. It updates provenance metadata and exact member inventories,
patches the inner extensions and hashes in both retained setup kits, and brings
the developer archive to the same committed source snapshot. It compares every
committed source member with the builder's Git export bytes. Dependencies, extension manifests,
saved layouts, manuals, changelog and example data are retained unchanged.

The script also regenerates build/public checksums and the local public-asset
manifest, copies the unchanged manual tree and runs Blender's extension-archive
validator on both platform ZIPs in an isolated profile. No dependency fetch,
layout generation, native installation, full rebuild or publication is requested.

Archive patch execution and its final receipts are pending at this source
checkpoint. Rhys confirms the current changelog text is final. It retains its
8 December entry and is not edited by this operation.

The retained first attempt under `B4/p69` patched the two extension ZIPs, then
stopped at its developer-source assertion: raw Git blob bytes omit the Windows
line endings applied by `git archive`. The corrected check uses the exact
original export representation. That partial attempt is not the delivery set.
