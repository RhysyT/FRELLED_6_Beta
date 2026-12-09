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

## Completed patch and validation

The patch is complete, using source checkpoint
**85e1b2c** and retaining version **6.0.0-beta.20261209.1**. Five code-bearing
archives were patched without fetching/rebuilding dependencies or regenerating
Blender layouts. Rhys confirms the current changelog text is final. Its 8 December
entry and all packaged/downloadable/hosted copies remain unchanged.

| Archive | Verified changes | Other payload members retained |
| --- | --- | ---: |
| Windows extension | Shutdown source, release metadata and file inventory | 374 |
| Linux extension | Shutdown source, release metadata and file inventory | 375 |
| Developer ZIP | Matching committed source/test/report updates, source link and inventory | 3,712 |
| Windows setup kit | Inner extension and kit metadata/inventory | 69 |
| Linux setup kit | Inner extension and kit metadata/inventory | 69 |

Every other extension member, including all 24 wheels per platform, the Linux
cursor library, manifests, saved layouts, licences, manual and changelog, is
byte-for-byte unchanged. The developer snapshot matches the exact Git export for
the new source checkpoint. Both setup kits embed the corresponding direct-install
ZIP exactly. All member hashes, unique/safe paths and CRCs pass the rewrite checks.

Blender's extension archive validator passes for both platform ZIPs in an isolated
profile. The six public asset sizes/hashes and regenerated checksum list pass
the final independent check. All 19 protected input files, including original
archives, normal preferences and the authoritative changelog, remain unchanged.
The normal preferences file inventory is also unchanged.

[Patch audit](evidence/patch-audit.json), [build manifest](evidence/build.json),
[public asset manifest](evidence/publication.json),
[checksums](evidence/SHA256SUMS.txt), [final checks](evidence/FINAL_CHECK.json),
[Windows validator](evidence/validate-windows-x64.log),
[Linux archive validator](evidence/validate-linux-x64.log).

The current download paths (relative to the checkout) are:

- `../Beta Release Testing/B4/p70/packages/frelled-6.0.0-beta.20261209.1-windows-x64.zip`
- `../Beta Release Testing/B4/p70/packages/frelled-6.0.0-beta.20261209.1-linux-x64.zip`
- The developer and both setup ZIPs are in that same `packages/` folder.
- Public checksums, release notes, unchanged manual/M33/changelog downloads and
  the manual tree are under `../Beta Release Testing/R49/p70/`.

The original unpatched candidates remain under `B4/r68` and `R49/r68`. The
standalone manual and third-party-source ZIPs retain their original complete-file
hashes. No native installation, Linux rerun of the shutdown guard, full regression
rerun, push, tag, publication or manual-hosting update was performed here. The
guard retains its preceding 42-assertion source validation, and Rhys's sequence
confirmation applies to the otherwise unchanged candidate runtime.

The retained first attempt under `B4/p69` patched the two extension ZIPs, then
stopped at its developer-source assertion: raw Git blob bytes omit the Windows
line endings applied by `git archive`. The corrected check uses the exact
original export representation. That partial attempt is not the delivery set.
