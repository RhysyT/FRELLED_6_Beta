# Beta candidate preparation — 8 December 2026

Rhys requested release steps 1–3 today, ahead of his Linux test on 9 December.
Candidate version: **6.0.0-beta.20261209.1**. The future date identifies the planned
release day. The authoritative changelog remains unchanged with its current
8 December entry, as requested. This is a local candidate, not a published release.

## Frozen inputs and outputs

Source checkpoint: **dbe1e41e13ebb3a1f77628a080d459e41bcc5ca4**. It includes Rhys's
final help/manual edits, the completed blackground help, updated versioned links
and corrected release-note text describing the GPU default and current changes.
No application runtime changed after the regression-validated `f64fe13` checkpoint.
The untracked `index.md.backup` is excluded from all archives. Unrelated AGENTS,
Roadmap and deleted TechGuide edits remain outside the release-input commit.

Paths below are relative to the checkout:

| Output | Location |
| --- | --- |
| Built archives and source companions | `../Beta Release Testing/B4/r68/packages/` |
| Manual export | `../Beta Release Testing/R68/manual/` |
| Public asset manifest, checksums, release notes and manual tree | `../Beta Release Testing/R49/r68/` |

The selected public downloads are the Windows and Linux direct-install ZIPs,
matching developer ZIP, standalone manual ZIP, optional `M33.fits` and
`Changelog.txt`, plus `SHA256SUMS.txt`. The manifest references the three large
build archives in place. The older setup kits and complete third-party-source
companion remain local under the existing delivery policy.

[Build receipt](evidence/BUILD.json), [public selection](evidence/publication.json),
[checksums](evidence/SHA256SUMS.txt), [release-note draft](evidence/release-notes.md).

## Validation completed

- The fresh manual export passes with **53 pages, 269 checked HTML references,
  88 unchanged source files and zero warnings**. [Receipt](evidence/MANUAL_EXPORT.json).
- The exact final archives pass **36 Windows and 38 Linux delivery checks**:
  inventories, sizes/hashes, CRCs, committed source identity, locked wheels,
  licences/source companions, offline manual/changelog and script-free layout.
  Both audits retain all **385 protected files** and normal Blender configuration
  inventories unchanged. [Windows](evidence/windows-delivery.json),
  [Linux](evidence/linux-delivery.json).
- **20 additional consistency checks pass**, covering the six selected downloads,
  checksum list, all 59 hosted files, standalone/hosted manual agreement,
  changelog copies, backup exclusion, current links/release text and preservation
  of the original user edits and changelog bytes. [Audit](evidence/CANDIDATE_AUDIT.json).
- The longest expected developer path is **233 characters**.
  [Forecast](evidence/PATH_FORECAST.json).

These are export/build/archive checks on Windows. No new installed-package
Windows or native Linux smoke test was performed, and no scientific regression
was repeated for this documentation/packaging-only checkpoint. The preceding
[full regression and focused repairs](../regression-suite/2026-12-08/full-run/README.md)
remain the source-validation evidence.

## Linux handoff and remaining work

The direct-install file for the Linux test is:

`../Beta Release Testing/B4/r68/packages/frelled-6.0.0-beta.20261209.1-linux-x64.zip`

Its SHA-256 is
`794946bd527b1e9b0fde4d40d2bf808e79591566021bbc726501be879768abe4`.
After transferring it, the known Blender executable is:

```bash
sha256sum frelled-6.0.0-beta.20261209.1-linux-x64.zip
/home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

The remaining installed-package checks are fresh installation and upgrade,
working-folder popup ownership, default GPU/M33 loading, switching between 2D
and 3D, save/reopen and a short animated FITS sequence. The offline manual and
Blender Help links also need their installed-package smoke check. The ZIP is
installed intact through Blender's "Install from Disk" route.

After Rhys changes the changelog date, its embedded, downloadable and hosted
copies need refreshing, followed by new archive inventories and checksums.
That refresh should retain the tested application/dependency bytes and version.
Today's hashes identify today's candidates, so the final release must use the
refreshed checksum list. The original changelog remains authoritative.

No push, release tag, GitHub draft/upload/publication, installed-extension update
or manual hosting update was performed. Publication remains pending the native
checks and changelog refresh.
