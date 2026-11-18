# Phase 6, Stage 3J — managed non-Qt dependencies with installed startup

**Windows and native Mint passed all 137 assertions.** See the
[native report/screenshot assessment](NATIVE_RESULT_2026-11-18.md).
The next bounded batch is [Stage 3K update/reinstall preservation](../stage3k/README.md).
The original handoff below remains as reproduction history.
[Stage 3I's supplied native result](../stage3i/NATIVE_RESULT_2026-11-18.md) passes
39 assertions, including the queued-setup transition and actual project reopening.

## Scope and implementation

This batch combines the installed viewer/profile route with Blender-managed
dependency wheels. It uses the **22 unchanged non-Qt wheels** selected and tested
in Stage 3C. No dependency version, scientific algorithm or production viewer
source changed. Qt, PySide6 and shiboken are excluded. Experimental Qt 6.9.3 and
the accepted 6.11.2 pin policy remain unchanged.

The [builder](../../../tools/stage3j_bundle.py) snapshots the viewer and harness,
but does not duplicate the retained wheels in the transfer ZIP. The
[runner](../../../tools/stage3j_runner.py) verifies the Stage 3I and Stage 3C
manifests, copies the verified Stage 3C wheels into a new extension build tree,
and lists them in the extension manifest. Blender's own extension build,
validate and `install-file -e` commands install/enable it in a fresh isolated
profile. Saved enabled state gives Blender persistent ownership of the wheels.
Resources retain Windows extended-path extension addressing.

The Stage 3J startup observer supplies **no scientific dependency path**. It
observes startup and checks package metadata and origins. Blender makes its
managed site available before installed code is imported. The existing
`runtime_locations.dependency_sites` and child-only worker bootstrap supply that
site to an owned standalone worker. No pip invocation, network download or
system/development Python modification occurs.

Stock Blender already provides `packaging 25.0`, matching the selected pin. Its
stock origin is explicitly allowed. The manifest still contains the unmodified
22-wheel set. Stock NumPy/OpenImageIO retain their existing roles. This stage
does not attempt to strip wheels or redefine the accepted closure.

## Actual checks

Windows r2's final job is `Stage3J/Jobs/j-p7xtj5ic`:

- **45 first-start assertions:** installed startup/profile/save contracts, all
  22 pinned versions/origins, managed worker-site discovery and an owned worker
  importing Astropy/SciPy/Matplotlib from that site without Qt.
- **43 reopen assertions:** actual generated `.cmd` with punctuation/Unicode,
  restored marker/project/workspace/keymap, active runtime and managed package pins.
- **25 fresh-process cycle assertions:** managed registration, pin versions,
  disable and enable restoring registration once.
- **24 removal assertions:** absent extension/registration, 21 managed package
  metadata entries no longer discoverable, and stock packaging retained.

Both GUI process trees exited empty. Normal preferences, 88 selected metadata
files from stock Blender and the old private site, and all checked bundles were
unchanged. The old private site is read only for preservation comparison and is
never supplied to the new Blender/worker processes. No Stage 3J Blender/Python
processes remained. The longest budgeted ordinary code path was 169 characters.

Windows removal logs report loaded native modules that cannot be removed in the
same process. Blender's next fresh-process startup clears the deferred files.
The final disk check found **no native-module or METADATA remnants** in the removed
managed site. This restart boundary matters for release update/removal design.
The warnings remain in the retained report, not hidden or treated as a first-pass
clean removal. No manual deletion was used to make this check pass.

The [summary](evidence/summary.json), [full report](evidence/WINDOWS_STAGE3J_MANAGED_REPORT.txt),
[worker receipt](evidence/worker.json) and package identities retain the evidence.
The first viewer screenshot shows expected FRELLED controls. Empty-viewer
screenshots do not establish scientific data rendering.

Windows r1 reached managed startup but rejected stock packaging's origin. It
also lacked saved enabled ownership, causing removal attempts on exit. Its new
profile/attempt remain outside Git. r2 recognises the exact stock pin and uses
Blender's enabled installation route. Only this integration batch was repeated.
Completed FITS, Qt, capacity, live-service and full regression checks were not run.

## Native Linux handoff

The package is `../Beta Release Testing/Packages/FRELLED_Linux_Stage3J_Managed_r1.zip`,
792,791 bytes (about 774 KiB). SHA-256:
`ebbb5e8f233e09857693268d40363874a20daf6171a9762f070f3a520b222694`.
All 220 archive members passed CRC/hash verification. All 219 harness payload
files match Windows. Platform wheel names/hashes differ as recorded in manifests.
The ZIP has the stage-named root `FRELLED_Linux_Stage3J_Managed_r1`.

To run it, extract beside retained `FRELLED_Linux_Stage3I_Installed_r4` and
`FRELLED_Linux_Stage3C`, keeping all earlier jobs/dependencies. From the new folder:

```sh
python3 RUN_MANAGED_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

No clicks or downloads are needed. The return files are
`LINUX_STAGE3J_MANAGED_REPORT.txt`, `first-viewer.png` and `reopen-viewer.png`.
[Instructions](INSTRUCTIONS.txt) describe optional earlier-folder arguments.

This remains an experimental profile/harness rather than a user installer.
Missing-dependency UX, activation rollback, update/reinstall policy, stable
installation identity, targeted installed science/animation checks and Qt/native
library release decisions remain separate. Earlier project/profile location
constraints remain. Native Mint must pass before advancing this integration.
