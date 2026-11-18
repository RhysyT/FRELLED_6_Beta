# Phase 6, Stage 3H — installed-viewer lifecycle prototype

**18 November 2026: Windows installed-viewer checks passed. Native Mint also passed
all 61 checks.** See the [native assessment](NATIVE_RESULT_2026-11-18.md).
[Stage 3G's supplied Mint result](../stage3g/NATIVE_RESULT_2026-11-18.md)
passes its 32 assertions and actual folder-button path. This stage moves only
viewer registration and file loading into an experimental installed extension.
It is not a complete installed application or release dependency package.

## Implementation and boundary

The [experimental wrapper](../../../tools/stage3h_extension/__init__.py) imports
the viewer within `bl_ext.frelled_h.frelled_stage3h`. It does not insert its code
directory into `sys.path` or publish global `viewer`/`frelled_animation` aliases.
It refuses to enable alongside an already-registered source `viewer`.

The first actual enable exposed Blender's restricted registration context:
`viewer.register()` reached particle restoration while scene data was unavailable.
The wrapper now schedules activation in the event loop and installs a persistent
`load_pre` callback to register RNA before reading a file. Disable cancels pending
activation, removes that callback and unregisters the viewer. This preserves
ordinary source startup. Error rollback for partially failed viewer activation,
production startup/identity and simultaneous-installation policy remain later
integration concerns.

[animation_modules.py](../../../FRELLED%206/viewer/animation_modules.py) resolves
animation helpers beside the active viewer package. Four viewer modules use it
instead of assuming a top-level `frelled_animation` import. Source use still
resolves the existing top-level helpers. No animation algorithms were changed.

The test installs a wheel-free extension using Blender's own build, validate,
install and remove commands. It explicitly supplies the retained Stage 3G private
scientific site before enabling the extension. This test-owned preparation is
not a new production dependency hook. Qt is never imported. Qt 6.9.3 remains
experimental and the accepted 6.11.2 pins are unchanged.

The copied development blend supplies an empty layout only. In a background
preparation step its startup Text and `frelled_code_root` are removed, and the
supported `saving.save_project` writes a new disposable layout. Only the
source-launcher save hook is temporarily suppressed for this fixture. Installed
project launchers are deliberately outside this batch. Subsequent test processes
enable the installed extension explicitly before opening this script-free layout.
They establish registration across fresh processes, not persisted auto-enable
or complete installed-project save/reopen behaviour.

## Checks actually run

The [Windows lifecycle receipt](evidence/windows-receipt.json) records **53 passing
assertions**, including setup and fixture preparation, 22 background checks,
25 visible checks and removal verification. Both background and visible sessions
exercise three disable/enable cycles, repeated layout loads, installed module
origins, panel polling, handler uniqueness and runtime-timer cleanup.
The [viewer screenshot](evidence/installed-viewer.png) shows the FRELLED controls
after the final cycle and a three-second settling interval, without a script-block
popup. The viewer stays open another four seconds before quitting.

The [supplementary UI receipt](evidence/windows-ui-receipt.json) adds **12 passing
assertions** including its own isolated setup/removal. It tests deferred event-loop
activation, disabling before activation, removal of activation hooks and the
revised folder dialog. The [chooser screenshot](evidence/chooser.png) visibly fits
Rhys's exact shorter sentence and omits “This creates…”. This check does not
confirm a folder again. Stage 3G already supplied that native-button evidence.

[Nine import/dispatch checks](evidence/import-checks.json) verify all three helper
modules in source and installed namespaces, absence of global aliases, bundled
Python dispatch with spaces/exit status, and harness syntax. The runner hands
off to Blender's bundled Python before using newer Python APIs, accommodating
Mint's older system `python3`. Native execution remains pending.

The final Windows jobs are `Stage3H/Jobs/h-01ec_fud` (lifecycle, r3) and
`h-lval0jzz` (supplementary UI, r4). Both preserve normal preferences, 88 checked
metadata files and predecessor bundles. Their longest budgeted ordinary path is
169 characters. A final process enumeration found no Stage 3H Blender/Python
processes. Resources, caches and outputs use new short beta profiles. The
established installation, science inputs and image repositories were untouched.

Earlier attempts remain retained: r1 stopped at the source-profile workspace
overlap guard before Blender work. The harness now supplies its own disposable
workspace directly. r2 exposed restricted scene access during extension enable
([log](evidence/registration-restriction.log)) and a test error-callback signature
mistake. The corrected wrapper passed r3. r4 ran only the additional UI cases,
without repeating the completed lifecycle batch. The final handoff adds a
unit-checked bundled-interpreter dispatch and explicit scope metadata.

No FITS, Qt, live-service, capacity or full regression suite was repeated.

## Native Linux handoff

The [builder](../../../tools/stage3h_bundle.py) produced
`../Beta Release Testing/Packages/FRELLED_Linux_Stage3H_Installed_r1.zip`,
**769,222 bytes (751.2 KiB)**. All 214 archive members passed CRC/hash verification.
SHA-256: `779914af6d72096eba1f13e96968d2cc5a9c59c32e1b542cb44c47d089f6d215`.
The package contains no wheels, FITS data or Blender installer.

To run it, extract beside the retained Stage 3G folder, keeping G/F/E-r2/C jobs
and dependencies. From the new folder:

```sh
python3 RUN_INSTALLED_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

No clicks are required, including in the brief folder-dialog window. The report
is `LINUX_STAGE3H_INSTALLED_REPORT.txt`. `installed-viewer.png` and `chooser.png`
provide the visual checkpoints. [Full instructions](INSTRUCTIONS.txt) describe
the optional predecessor-folder argument. The wrapper code is identical to the
passing Windows version. Native Linux behaviour remains to be assessed.

## What remains in Stage 3

Update: native Stage 3H is now assessed as passing. [Stage 3I](../stage3i/README.md)
implements the next startup/project-reopening batch and awaits native Mint checks.

After native Stage 3H assessment, roughly **three further bounded batches** remain:

1. Connect installed startup to the working-folder profile and supported project
   saves/reopen launchers, removing reliance on source startup Text and code paths.
2. Combine that route with managed dependency installation, restart, update/removal
   and missing-dependency handling. Settle the Linux Qt/native-library policy
   separately before promoting any experimental candidate.
3. Close the relevant native integration gaps: targeted animation ownership,
   OS-native dialogs and broader GPU/platform checks. Mac work remains conditional
   on the tester/hardware decision. Settled science checks need no blanket repeat.

That is a planning estimate, not three guaranteed conversations. Integration
findings may split a batch. Release licensing/notices, final distribution packages
and ReadTheDocs work remain later Phase 6 work, not evidence that Stage 3 is done.
