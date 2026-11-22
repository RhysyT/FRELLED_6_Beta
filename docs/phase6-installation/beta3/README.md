# Windows and Linux beta.3 setup packages

22 November 2026. **6.0.0-beta.3** packages are built locally for Monday's
Gallifrey and mini-PC testing. Source is **`e0174b3d7e14bb5cd6be86b4625d15edfe27f94c`**,
the [regression checkpoint](../../regression-suite/2026-11-21/README.md).
No production or build code changed for this delivery. No push or publication
was performed.

## Delivery

All artifacts are in `../Beta Release Testing/B4/n22/packages/`:

| Artifact | Approximate size |
| --- | --- |
| `FRELLED-6.0.0-beta.3-windows-x64-setup.zip` | 160 MB |
| `FRELLED-6.0.0-beta.3-linux-x64-setup.zip` | 190 MB |
| `FRELLED-6.0.0-beta.3-developer.zip` | 226 MB |
| `FRELLED-6.0.0-beta.3-third-party-sources.zip` | 1.12 GB |

The setup ZIPs contain the actual extension ZIP and the established
Install/Start/Remove entry points. The outer setup ZIP is not itself the Blender
extension. Only the relevant setup ZIP is needed for ordinary installation and
testing. Developer and third-party source companions remain beside it.
[SHA-256 checksums](evidence/SHA256SUMS.txt) identify all four artifacts.

Both platforms now carry the accepted lookup shader, live precision/mode-colour
refinements and existing help. The untracked `FRELLED 6/docs/manual/` drafts are
excluded from the recorded source export and both user/developer deliveries.
The illustrated offline manual remains future work. Existing 33 in-Blender help
pages are included unchanged.

## `tools/build_release.py`

The unchanged Stage 4B recipe built both targets at version `6.0.0-beta.3`, job
`n22`, using the established Windows Blender 5.2.1 and cached verified inputs.
No downloads, dependency installation, system setup or normal-profile repair
occurred. Matched Qt Essentials/shiboken 6.9.3, other dependency pins, upstream
sources and notices retain their accepted policy.

The [build receipt](evidence/build.json) records the source revision, unchanged
recipe hash and artifact hashes. Blender's extension build and validate commands
passed for each target. Generated layouts have one scene, zero objects, no
embedded scripts and no external references. Their receipts and CLI logs are
retained under [evidence](evidence/).

## Archive and preservation checks

The independent [delivery report](evidence/delivery.json) passes **75 checks**:

- All four artifact sizes, SHA-256 hashes and CRCs match their receipts and the
  checksum file.
- Both setup ZIPs have matching enclosing folders, safe member paths and actual
  successful extraction. Extracted kit files match their recorded hashes.
- Inner extension membership and all indexed hashes match. Platform/version and
  source identity are explicit.
- Each target contains all 24 locked wheels with exact hashes and pins, plus
  **176 authoritative Python files**, the two catalogue HTML/JavaScript resources
  and **33 help pages**, compared directly with the recorded Git revision.
- Windows entry points retain CRLF. Linux entry points retain LF and executable
  ZIP permissions. Linux instructions include
  `/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
- The developer bundle includes the portable writing guide and omits the
  unfinished manual.
- All **324 enumerated normal package/preference and manual-draft files** have
  unchanged before/after hashes. The maintained viewer template still matches
  its recorded Git source.

The preservation snapshot stays in `../Beta Release Testing/P3/`. This check
covers its enumerated files. It does not restore the ordinary extension
dependency directory cleared during the earlier regression incident.

## Output and limits

Build output is about **4.35 GB**, and P3 logs/extracted verification copies about
**350 MB**, totalling **4.70 GB**, below the 5 GB alert threshold. The longest
selected/developer path is 224 characters. Extracted setup paths are at most 142
characters. Earlier packages, caches, projects and test evidence were preserved.
Together with the preceding regression task's 485 MB, accumulated new output is
about **5.18 GB**. Rhys was notified of crossing the recorded 5 GB alert threshold.
No cleanup was performed.

This pass verifies construction and delivered content on Windows. These new
packages were **not installed or run as installed viewers** on Windows or Linux.
The earlier accepted [Stage 4B Windows/Mint installation evidence](../stage4b/README.md)
and fresh source regression evidence remain relevant without establishing new
native beta.3 results. No installation matrix or full regression was repeated.
Next: Rhys's Monday testing and continued manual writing. MkDocs/GitHub Pages is
the preferred initial documentation route, with Read the Docs optional later.
