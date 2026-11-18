# Phase 6, Stage 3G — isolated source profile and first-run working folder

**18 November 2026: the source-profile prototype has 21 passing profile tests,
21 passing shell checks, a failing/passing Windows batch reproduction, and 32
passing isolated Windows first-run/worker/reopen assertions. Native Mint also
passed all 32 assertions, including actual button confirmation.** See the
[native assessment and screenshots](NATIVE_RESULT_2026-11-18.md). The preceding
[Stage 3F Mint report](../stage3f/NATIVE_RESULT_2026-11-18.md) is assessed as passing.

## Source use and first run

For a source installation with scientific dependencies already available,
`Start_FRELLED.cmd` opts into the separate profile on Windows. The Linux command
from the source checkout root is:

```sh
FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Start_FRELLED.sh
```

The existing `Open_FRELLED` entry points retain their ordinary source behaviour.
`Start_FRELLED` selects the isolated route. It uses the selected Blender's bundled
Python, separate resources and a first-run working-folder dialog. The dialog's
**“Use this folder”** action creates `Image Repository/`, `Work/Jobs/` and
`Work/Logs/` beneath the chosen folder. Projects can be saved elsewhere. This
working-folder choice does not itself declare or save a science project.

The choice is stored in the launch profile and reused on later launches. A missing
or unreadable workspace setting requires a new choice rather than falling back
to the old development folders. Cancel leaves setup available in the “FRELLED”
sidebar tab and does not confirm a folder. Native cancellation was not automated
in this batch. Existing files in a chosen folder are retained. No assets are
relocated or deleted. Explicit central-repository choices made in Project
management continue to take priority over the initial workspace default.

## Implementation and isolation

[launch_profile.py](../../../FRELLED%206/launch_profile.py) is a standard-library
source launcher/service. Its default profile is beneath
`LOCALAPPDATA/FRELLED6/profiles/<source-id>` on Windows or
`XDG_CONFIG_HOME/FRELLED6/profiles/<source-id>` (normally `~/.config/...`) on Linux.
`FRELLED_PROFILE_DIR` can explicitly select another profile. The source-location
identity separates different checkouts. The source prototype does not yet provide
an installed-extension identity or migration policy.

The launcher creates and supplies configuration, scripts, datafiles, extensions,
Astropy/Matplotlib paths, caches, app-data and temporary folders before starting
Blender. Windows extension paths retain extended addressing. Inherited Blender,
Python, Qt and FRELLED location overrides are removed from this child environment
before the explicit profile settings are applied. Normal preferences and system
Python/PATH are not edited. A fresh profile's splash preference is prepared only
in its asserted isolated config. Preference autosaving is disabled before loading
the viewer. Ordinary interactive console output remains available.

[profile_bootstrap.py](../../../FRELLED%206/viewer/profile_bootstrap.py) handles
the folder dialog before viewer import, then opens the trusted source blend and
activates the existing session-only Blender 2.7 keymap. It guards the config path
and uses trusted auto-execution for the file load. Atomic `workspace.json` stores
the folder choice. Roots overlapping source/profile directories, conflicting
files and escaping subfolder links are refused. The latter guard is implemented
but symlink behaviour was not separately exercised on Windows.

`work_paths` and `image_repository` retain their authoritative APIs. Session
environment settings route disposable jobs and durable image assets separately.
No cleanup is added. Structured launch receipts go into the profile's `Logs`
for the first unconfigured start, then `Work/Logs` when a workspace is known.
Saved reopen launchers remember `FRELLED_ISOLATED` and `FRELLED_PROFILE_DIR`, so
they select the same profile rather than the ordinary source environment.

This remains a **source-profile prototype**. Stock Blender still needs the
future installed dependency extension for normal use. The probe alone supplies
the already-tested private dependency site through a test-owned user-startup
module. It does not add a production dependency hook or alter managed dependency
discovery. No wheel installation, accepted Qt pin, scientific algorithm, display
default or installed-viewer lifecycle changed.

## Windows bug found in generated reopen files

Actual Windows reopening exposed an existing generated-batch defect. The
[harmless reproduction](../../../tools/check_stage3g_windows_batch.py) dispatches
the same punctuation/Unicode filename to a recording batch target. LF failed
with truncated commands such as `etlocal` and `hcp`. CRLF returned zero and
preserved the isolation flag. The [two results](evidence/windows-batch-reproduction.json)
are retained. This was not a Blender scientific or path-length failure.

[project_launchers.py](../../../FRELLED%206/viewer/project_launchers.py) now writes
Windows `.cmd` bytes with CRLF and POSIX `.sh` bytes with LF. Windows command text
is unchanged when a profile is not requested. An owned old LF launcher is updated
when the viewer is saved again. Custom files retain the previous alternate-name
and refusal protection. Existing projects were not bulk-rewritten. Rhys was
informed of this additional bug fix during the work.

## Checks actually run

[Profile tests](../../../tools/check_stage3g_profile.py) passed **21** assertions
for new choice/persistence, inherited path isolation, existing file preservation,
source/profile overlap refusal, conflicting files, corrupt/unavailable settings,
separate job/assets roots and explicit Project management repository preference.
[Shell checks](../../../tools/check_stage3f_launchers.py) passed **21** assertions,
including the three new isolated-route/profile-quoting cases, existing relocation
and custom-file cases, and retained Windows command text with native CRLF.
These tests use fresh short beta jobs and no science data.

The actual Windows run used the separate stock Blender 5.2.1 and both real `.cmd`
entry chains. Its final job is `Stage3G/Jobs/g-el9utr4r`, harness r7. The
[receipt](evidence/windows-receipt.json) and
[driver results](evidence/windows-driver.json) record **17 first-run and 15 reopen
assertions**. They cover full source registration, private resources, keymap,
persisted choice, separate jobs/images, no implicit science project, a supported
save outside the workspace, profile-aware reopening and retained fixture data/jobs.
A real owned standalone worker inherited the workspace/profile and wrote its
job/log only beneath `Work`. Both phase exits and owned-tree checks passed.
Normal preferences, 88 selected stock/private metadata files and predecessor
bundles were unchanged. Final [enumeration](evidence/remaining-test-processes.json)
found zero test processes. Detailed original logs remain outside Git.

The [dialog layout](evidence/attempt-r2-chooser.png) was inspected from Blender's
own screenshot. Labels, folder control and buttons were readable. The computer-use
helper failed twice (`FrameArrived timed out`, then `window capture timed out`),
so mouse automation stopped. Windows confirmation therefore used the actual
chooser operator API **before** displaying a modal. The actual confirmation-button
path subsequently passed on Mint. The [first](evidence/windows-first-viewer.png) and
[reopened](evidence/windows-reopen-viewer.png) empty-viewer images show the expected
panels with no blocked-script/setup popup. They do not establish GPU rendering.

Earlier attempts are retained as receipts and external jobs: r1's Windows site
guard rejected the established shortened site path before viewer startup. r2 was
stopped after capture failed. r3's attempt to call a second operator while the
modal was open crashed in Blender's native `WM_operator_call_py`; that automation
method was abandoned. The API path now cancels the pending initial-dialog timer
before opening the viewer. r4 checked job accounting too soon after worker exit,
then added the maintained stop/settle step. r5 exposed the wrapper's CMD invocation
quoting issue. r6 corrected quoting and exposed the LF serialization defect above. No native
button-crash fix is claimed from changing the test method.

Completed FITS, Qt, lifecycle, capacity and installation suites were not repeated.
Only affected launcher/profile paths were checked after each relevant correction.

## Native Mint handoff and next boundary

The [builder](../../../tools/stage3g_profile_bundle.py) produced
`../Beta Release Testing/Packages/FRELLED_Linux_Stage3G_Profile.zip`,
**776,870 bytes (758.7 KiB)**. SHA-256:

`8a180f5f8ac432495f98a4da4dc4009ae511d1e6d27de671a0112781fd144a48`

CRC and all 217 member hashes passed. The
[manifest](evidence/linux-x64-manifest.json) and
[package receipt](evidence/linux-x64-bundle.json) retain identities. No FITS data,
new wheel or installer is included. Keep the C/E-r2/F folders and passing jobs.

After extraction beside those folders, the command in the new folder is:

```sh
python3 RUN_PROFILE_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

The first window needs one click on **“Use this folder”**, leaving the pre-filled
test path unchanged. No more clicks should be needed. The second launch should
remember the folder/profile. Return `LINUX_STAGE3G_PROFILE_REPORT.txt` and, if
practical, the generated screenshots. [Full instructions](INSTRUCTIONS.txt)
describe optional earlier-folder arguments. All new outputs stay in this fresh
test job. The prior passing Stage 3F report need not be rerun.

Stage 3G's native Mint execution and button path are now assessed as passing.
[Stage 3H](../stage3h/README.md) begins installed-extension registration and file
loading. Combined dependencies/startup remain later integration steps.
Qt release/native-library policy, OS-native dialogs, animations,
broader GPU/Mac checks, licensing and release packages remain separate. Source
projects retain their existing code-location dependency and external-move limits.
