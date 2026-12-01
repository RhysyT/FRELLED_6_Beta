# Stage 48 — Linux direct-install ZIP

1 December 2026. Rhys requests the Linux equivalent of the accepted Windows
direct-install extension, including the completed first user-feedback round.
The Windows ZIP and user manual are outside this build's scope.

## Candidate

Version: **6.0.0-beta.20261201.1**. Source checkpoint: **a90bc62**.
This contains the accepted Stage 46 spectral and Stage 47 query corrections.
No runtime changes were needed. The existing builder already supports Linux and
the root-level direct-install ZIP. The Stage 45 delivery checker now accepts an
explicit Linux target and checks its bundled cursor library and provenance.

Build directory: `../Beta Release Testing/B4/l48/`.
The main artifact is
`packages/frelled-6.0.0-beta.20261201.1-linux-x64.zip`.
The maintained builder also produces its existing setup ZIP, matching developer
ZIP and third-party-source ZIP. These companions retain the existing distribution
policy. Nothing is published or pushed.

| Artifact | Decimal MB |
| --- | ---: |
| `frelled-6.0.0-beta.20261201.1-linux-x64.zip` — direct installation | 190.1 |
| `FRELLED-6.0.0-beta.20261201.1-developer.zip` | 270.5 |
| `FRELLED-6.0.0-beta.20261201.1-third-party-sources.zip` | 1119.5 |
| `FRELLED-6.0.0-beta.20261201.1-linux-x64-setup.zip` — older route | 190.2 |

The direct ZIP's SHA-256 is
`e91c6816316ddf34f99648f5c503e0116b94533d552176f4caa77bf7323cf55e`.
[Build receipt](evidence/build.json), [checksums](evidence/SHA256SUMS.txt).

The build uses the established Windows Blender 5.2.1 to construct the script-free
layout and build/validate the Linux extension. It reuses the 24 hash-verified
Linux wheels, pinned Qt/shiboken 6.9.3, the private Linux cursor library and the
cached upstream source archives. No dependency installation or download is needed.
Its separate build profile supplies isolated Blender resources.

As with the Windows direct-install build, no exported HTML manual or example FITS
cube is included. Only committed help/source content is packaged. Rhys's pending
help/manual, AGENTS, Roadmap and writing-guide edits remain untouched.

## Verification

Blender extension construction and manifest validation passed.
The [generated layout](evidence/template-linux-x64.json) contains one scene,
zero objects, no startup texts and no external references.
**29 delivery checks pass**, covering archive sizes, hashes, safe unique paths,
CRCs, the exact root-level inventory and member hashes, the Linux manifest and
24 locked wheels, cursor library/notice/provenance, committed runtime/help,
lifecycle wrapper, developer/source companions, checksum list and script-free
layout. The normal Blender configuration inventory also matches its pre-build
snapshot. [Delivery receipt](evidence/delivery.json).

The overall checker deliberately exits with a preservation failure:
**385 of 386 protected files match**, while `Roadmap.md` changed during the task.
No packaging/check command writes to that file, and it was left untouched and
unstaged. The receipt retains this difference separately from the successful
archive checks. The checker now writes its completed receipt before raising a
preservation failure, so an unrelated concurrent edit does not hide the package
results. The packaged checker is the earlier source-checkpoint version. This
receipt records the final external checker's SHA-256.

The [pre-build path check](evidence/paths.json) gives a longest anticipated
source/developer path of 233 characters. No wheels are extracted or scientific
products generated here. No native Linux installation, interactive check or
scientific regression was run for this packaging task.

## Gallifrey review

For native review, the known Blender executable is
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
In Blender's Preferences, the "Get Extensions" top-right menu's "Install from Disk"
accepts the main ZIP directly. It should offer the working-folder chooser on first
activation, then remember the selected folder across restarts.

Useful checks are opening a FITS cube, extracting a spectrum, saving/reopening a
project and restarting Blender to check working-folder persistence. Existing
native Linux evidence applies to the earlier installation route. This exact
direct-install ZIP still needs native installation and interactive review on
Gallifrey. No Linux execution or full scientific regression is claimed here.

**Native feedback, 1 December:** Rhys confirms this direct-install ZIP works
exactly as intended. He accepts the Linux installation route and requests public
release preparation, including the updated manual and a matching Windows ZIP.
This is user confirmation, rather than a new automated native test receipt.
