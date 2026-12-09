# Candidate archive patch — 9 December 2026

Rhys confirms that the synthetic FITS animation sequence executed entirely as
expected on Gallifrey. This completes his reported native sequence check,
alongside the preceding installation/upgrade, shader, renderer, save/reopen and
turntable checks.

He requests applying the tested closing-warning guard to the existing ZIPs
without a full rebuild. The operation retains the unpublished version
`6.0.0-beta.20261209.1` and preserves all originals under `B4/r68` and `R49/r68`.
The new outputs use `../Beta Release Testing/B4/p69/` and `R49/p69/`.

`patch_candidates.py` repacks the existing archives using the established
verified ZIP rewrite helper. The only runtime replacement is
`viewer/__init__.py`. It updates provenance metadata and exact member inventories,
patches the inner extensions and hashes in both retained setup kits, and brings
the developer archive to the same committed source snapshot. It compares every
committed source member with Git's blob hash. Dependencies, extension manifests,
saved layouts, manuals, changelog and example data are retained unchanged.

The script also regenerates build/public checksums and the local public-asset
manifest, copies the unchanged manual tree and runs Blender's extension-archive
validator on both platform ZIPs in an isolated profile. No dependency fetch,
layout generation, native installation, full rebuild or publication is requested.

Archive patch execution and its final receipts are pending at this source
checkpoint. The authoritative changelog still has its 8 December entry and is
not edited by this operation.
