# Phase 6, Stage 3I — installed startup and saved-project reopening

**Native r4 is now assessed as passing all 39 assertions.** See the
[native report and screenshot assessment](NATIVE_RESULT_2026-11-18.md).
The next batch is [Stage 3J managed dependencies](../stage3j/README.md).
The follow-up history below records the earlier pending states.

**Current status:** Linux r3's extra diagnostics show setup still queued when
the observer demanded an active runtime. The [r4 follow-up](FOLLOWUP_R4.md)
replaces the elapsed-time assumption with a bounded readiness wait and retains
a passing controlled delayed-start reproduction. The current handoff is
`FRELLED_Linux_Stage3I_Installed_r4.zip`. Native confirmation remains pending.

Previous status: Linux r2 failed at the runtime-timer assertion after saving.
Reopen was not attempted. The [r3 follow-up](FOLLOWUP_R3.md) records the assessment,
targeted activation-order correction and fixed ZIP root directory. The current
handoff was `FRELLED_Linux_Stage3I_Installed_r3.zip`. The r2 section below is retained
as the original package history.

This batch connects the installed extension to the existing isolated launch
profile and supported project saves. [Stage 3H's supplied Mint result](../stage3h/NATIVE_RESULT_2026-11-18.md)
passes all 61 checks. Stage 3I native Mint execution remains pending.

## Implementation

`launch_profile.py` accepts an explicit `--extension-module`. Its child environment
carries this identity to `viewer/profile_bootstrap.py`, which enables the extension
and checks its installed location before loading the file. The Stage 3H pre-load
hook registers the viewer properties before Blender reads them. The launcher
continues to apply the working-folder setting and session Blender 2.7 keymap.
Normal source launches omit the option and retain their existing route.

The profile guard now permits an explicitly installed route whose code is beneath
that profile's `resources/extensions`. Unmanaged ancestor/descendant overlap
remains refused. Working folders retain the separate jobs/images contract.

`saving.write_launcher` recognises the installed viewer namespace and gives
`project_launchers.write` the installed module, Blender and bundled Python paths.
Its generated `.cmd`/`.sh` invokes the installed `launch_profile.py` with the same
profile. Project filenames are resolved beside the reopen file. Custom launcher
protection is retained, as are CRLF batch files and LF shell files.

These reopen files currently depend on fixed Blender, profile and installation
locations. Updating, moving or removing those locations needs a later stable
launcher/identity policy. The installed prototype requires an isolated profile.
It is not ready for arbitrary enablement inside a normal user's Blender session.

## Test construction and limits

The harness creates a fresh short beta job/profile, installs the experimental
extension, and supplies a test working-folder choice. It constructs an unassigned,
script-free template from a new copy of the clean development layout. Template
construction intentionally suppresses source startup, strips startup Text and the
source locator, and disables template backup creation in isolated preferences.
All actual project saves use `viewer.saving.save_project`.

The test-owned profile startup module supplies the retained scientific dependency
site and observes the launched viewer. It does not enable the extension itself.
The maintained installed launch route does that. There is no new production
dependency injection. Combined dependency installation and startup are next.
No Qt, FITS, science-worker suite or broad regression rerun is included.

The first interactive process launches installed `launch_profile.py`, saves a
project outside the working folder, and exits. The second executes the actual
generated `.cmd`/`.sh` and verifies the saved marker, project directory, retained
work, profile, keymap, installed origins and active runtime. The two process trees
use the existing ownership backend and must be empty at exit. A new folder-button
confirmation is unnecessary because Stage 3G already supplied that evidence.

## Validation and retained attempts

Windows startup/reopen passed **35 assertions**. The affected source checks passed
**21 profile** and **21 launcher** assertions. Six additional checks exercise real
CMD/sh quoting and installed-profile boundaries. The shell test supplies Git's
utilities only in its child environment and normalises Git's `/c/` path spelling
when comparing the captured Windows target. No system PATH was changed.

Both screenshot phases wait three seconds after observing that the viewer opened.
They retain the expected FRELLED controls without blocked-script UI. Preferences,
88 checked metadata files and predecessor bundles were unchanged. The final job,
package identities, screenshots and check counts are retained under
[evidence](evidence/summary.json). Native Linux results remain pending.

Earlier attempts remain outside Git: r1 encountered the source-oriented profile
guard. r2–r4 reached installed startup but rejected project state inherited from
the Stage 3H saved layout, including after raw-property removal. The exact reason
that saved fixture retained effective project state was not established. Building
from the clean development layout instead passed r5. r6 disabled template backup
creation and passed numerically, but its reopened screenshot preceded redraw.
r7 adds the post-open settling interval. No scientific or UI-default change was
made to accommodate these fixture/capture failures.

The previous lifecycle-only prototype folders are preserved. New installed
profiles remain disposable beta artifacts. Activation-failure rollback,
managed dependency startup/update/removal, Linux Qt/native-library policy and
the remaining targeted platform/animation checks remain later work. Qt 6.9.3
is experimental and accepted pins remain 6.11.2.

## Linux handoff

The package is `../Beta Release Testing/Packages/FRELLED_Linux_Stage3I_Installed_r2.zip`
(778,370 bytes, about 760 KiB). SHA-256:
`d47613f89ed231afa6910f22320f94cca4b086cb7cf7d8f0da8051df441b4f9b`.
All 218 ZIP members passed verification. The 217 payload files match the tested
Windows bundle exactly. No wheels, FITS data or Blender installer are included.

To run it, extract beside the retained `FRELLED_Linux_Stage3H_Installed_r1` folder,
keeping all earlier jobs/dependencies. From the new folder:

```sh
python3 RUN_STARTUP_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

No clicks are required. The useful return files are
`LINUX_STAGE3I_STARTUP_REPORT.txt`, `first-viewer.png` and `reopen-viewer.png`.
[Full instructions](INSTRUCTIONS.txt) describe the optional predecessor argument.
The runner hands off from system Python to Blender's bundled Python before work.
Only the new test profile and jobs are written. Qt remains experimental.
