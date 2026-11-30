# Stage 45 — Windows direct-install extension

**Follow-up:** Rhys's quick Windows review is positive, but an intermittent
startup error exposed a cleanup import bug. The
[cleanup follow-up](CLEANUP_FOLLOWUP.md) records its controlled reproduction and
the Windows `.2` update. The `.1` build and checks below remain historical evidence.

30 November 2026. Rhys accepts Stage 39 as complete and requests Windows direct
installation first. Linux/Gallifrey follows his Windows review. Read the Docs and
automated GitHub publication remain separate work. No push or publication is
authorised by this implementation.

## Implementation

[`extension_entry.py`](../../FRELLED%206/extension_entry.py) supplies the installed
extension's working-folder chooser, persistent settings, Preferences controls and
Help entries. It defers scene access until Blender leaves restricted registration.
The existing wrapper selects this entry point for ordinary extension activation.
An explicit `FRELLED_EXTENSION_MODULE` retains the established isolated-launcher
lifecycle. Old experimental bundles without the new entry file also retain their
original lifecycle. Source startup and scientific code are unchanged.

The first activation asks for a working folder. Confirming creates the existing
`Image Repository`, `Work`, `Work/Jobs` and `Work/Logs` layout. Cancelling leaves
the current Blender scene available. Setup can be resumed through "Help" →
"Open FRELLED interface", or the extension's Preferences controls.

Settings live in Blender's per-extension user directory, outside the installed
code. The relative location is `.user/<repository>/frelled/` below Blender's
extensions directory. `workspace.json` stores the working-folder choice and
`management.json` retains the existing repository-management settings. Updating
the extension should retain these files. A configured activation uses the saved
folder without repeating the chooser. An unavailable/invalid saved folder offers
setup again.

Native Blender uninstall removes this extension-user directory. External work
folders and saved projects remain intact. Reinstall therefore asks for a folder
again. This is separate from disabling/re-enabling, which retains setup.

Opening FRELLED loads the existing script-free layout as a new, unsaved Blender
file. Blender's native Save/Don't Save/Cancel dialog protects unsaved work.
Marked FRELLED scenes receive the existing viewer setup and session keymap.
Disabling restores the previous keymap and the preferences/environment values
owned by the new entry point, alongside the viewer's existing cleanup.
When Blender's preference autosaving is enabled, the entry point saves the
enabled-extension choice before the viewer suspends autosaving for its temporary
session appearance. With autosaving disabled, the entry point does not force a
preference save. The existing working-folder field refresh behaviour is retained.

Direct-install project saves use the existing `viewer.saving.save_project` path
without generating a CMD reopening launcher. They reopen through Blender with
the extension enabled. Source and explicitly isolated installed sessions retain
their generated launchers. The entry point supplies the current Blender binary
and working/repository paths to existing scientific and animation workers.

The Help menu has a FRELLED group containing "Open FRELLED interface" and
"Report a FRELLED issue", followed by the existing Blender entries under a
Blender label. A published FRELLED manual link belongs to the Read the Docs work.

## Candidate build

Final source checkpoint: **`a3ec2391e0ba5c334c8fb272e5d41415e9c56633`**.
The initial implementation was checkpointed at `3f6ce34`. The maintained release builder's
`--direct-install` option adds a root-level, directly installable extension ZIP
to the existing setup/developer/source outputs. It does not replace the older
setup packaging. This candidate builds Windows only, using existing cached,
hash-verified wheels and source archives. No dependencies are installed into the
established Blender distribution.

Final output: **`../Beta Release Testing/B4/d46/packages/`**.
Preliminary output in `B4/d45/` is preserved.
Manifest version: **`6.0.0-beta.20261130.1`**. This date-bearing prerelease sorts
after the earlier numbered betas and before the eventual `6.0.0` stable release.
The existing 24 Windows wheel pins, Qt/shiboken 6.9.3 and manifest compatibility
policy are retained. Only Blender 5.2.1 LTS is exercised here.

This bounded candidate does not include an exported full HTML manual or example
FITS cube. Existing panel help comes from the committed source. Rhys's pending
help/manual edits remain untouched. Read the Docs setup and a manual rebuild
remain separate tasks. The developer and third-party-source downloads continue
to accompany redistribution under the existing licence policy.

| Artifact | Decimal MB |
| --- | ---: |
| `frelled-6.0.0-beta.20261130.1-windows-x64.zip` — direct installation | 159.7 |
| `FRELLED-6.0.0-beta.20261130.1-developer.zip` | 266.5 |
| `FRELLED-6.0.0-beta.20261130.1-third-party-sources.zip` | 1119.5 |
| `FRELLED-6.0.0-beta.20261130.1-windows-x64-setup.zip` — retained older route | 159.7 |

The first ZIP is the one for Blender's "Get Extensions" → top-right menu →
"Install from Disk". Its manifest and entry point are at the archive root.
The extra setup ZIP preserves the old delivery route but is not needed for direct
installation. [Build receipt](evidence/build.json) and
[all package checksums](evidence/SHA256SUMS.txt).
The direct ZIP SHA-256 is
`fc9aa24cbdbb92e9719802f0f41ba1037a3e247a9faea22a8da64b37385a0a34`.

## Validation

The maintained checks are [`check_stage45_windows.py`](../../tools/check_stage45_windows.py),
[`stage45_windows_probe.py`](../../tools/stage45_windows_probe.py) and
[`check_stage45_delivery.py`](../../tools/check_stage45_delivery.py).

Development fixtures under `../Beta Release Testing/S45/` established installation
through Blender's actual "Install from Disk" operator, native folder confirmation
and cancellation, unsaved-work cancellation, script-free new files, FITS worker
loading, a peak map checked against an independent NumPy maximum, project
save/reopen, two real animation frames, repeated disable/enable, source-viewer
handover and the isolated wrapper's original registration route. The installed
viewer, working-folder dialog, native unsaved-work dialog and grouped Help menu
were visually inspected.

**The final exact ZIP passes all 110 native assertions** in `S45/m`, across ten
phases. These cover the actual Preferences installation operator, folder
confirmation/cancellation, native unsaved-work confirmation/cancellation, a new
unsaved script-free layout, installed scientific-library origins, a real FITS
worker, an independently checked peak map, project save/reopen, two-frame native
animation, three disable/enable cycles, keymap/environment restoration, source
handover, legacy registration, a controlled update and restart, removal, dependency
cleanup on a fresh process and reinstallation. [Native results](evidence/windows.json).

The final exact ZIP also passes **11 default-autosave/first-run/restart assertions**
in `S45/n`. The test script does not manually save preferences after installing
or choosing the working folder. The extension remains enabled after restarting,
restores the folder and does not repeat setup.
[Persistence results](evidence/persistence.json).

**27 final delivery checks pass**, covering safe archive paths, CRCs, artifact
hashes and sizes, exact installed-file inventory/hashes, all 24 locked wheels,
committed code/help, source/version/platform identity, developer/source companions,
checksum list and the script-free empty layout. All **386 build-test protected
files** and **385 protected files in each native run** remain unchanged. The
normal Blender configuration inventory is unchanged. [Delivery audit](evidence/delivery.json).

The final [working-folder dialog](evidence/working-folder.png),
[unsaved-work dialog](evidence/unsaved-work.png), [Help menu](evidence/help-menu.png)
and [reopened test project](evidence/reopened-project.png) were visually inspected.
The small synthetic FITS cube is a numerical fixture, not a display benchmark.
[No stock test Blender processes remain](evidence/processes.json).

The preliminary finished archive passed the scientific, save/reopen, repeated
activation and source/legacy compatibility checks in `S45/h`. That run stopped
on a check which incorrectly expected native uninstall to retain extension
settings. The corrected focused lifecycle in `S45/k` passed all **39 assertions**.
The archive audit passed **27 checks**, with **386 protected files unchanged**.
The separate first-run/default-autosave/restart check in `S45/l` passed **11
assertions**, with **385 protected files unchanged**. These preliminary jobs remain
historical evidence. The final checks above supersede them for delivery.

Earlier development jobs retain corrected fixture timing, native operator-return
and uninstall assumptions. `S45/i` also retains a native shutdown timeout after a
fixture asserted before a deferred startup completed. The maintained checker now
waits for actual readiness and defers quitting until the callback returns. The
controlled upgrade fixture changes the manifest version and its inventories.
It is a test artifact, not a second release.

Tests use the separate stock Blender installation and explicit existing isolated
resource directories. The extension root is an **ordinary Windows path**, without
the old launcher's `\\?\` prefix. This exercises the current Qt 6.9.3 wheels at
the tested path depth. It does not establish installation at arbitrary long user
paths. No registry, drive mapping, normal Blender preferences or system Python
changes are made. The pre-build longest expected ordinary path is **233 characters**.

Next action: Rhys's Windows installation review.
Linux, live-service regressions, broader Blender-version coverage, Read the Docs
and GitHub release automation remain outside this batch.
