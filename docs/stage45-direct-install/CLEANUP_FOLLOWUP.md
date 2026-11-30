# Stage 45 — startup/import-failure cleanup follow-up

30 November 2026. Rhys reports that the direct-install extension loads cubes,
resolves sources, performs basic visualisation and declares project folders
successfully in his quick Windows check. He also observes normal startup after
uninstall. An intermittent error appeared while opening Blender. He cannot say
whether that opening used a launcher or the executable directly.

## Observed failure and bounded fix

His [combined screenshot](evidence/cleanup/reported-error.png) shows `addon_utils.disable` calling the installed
`extension_entry.unregister`. That cleanup imports the viewer because session
preferences have been captured. Importing the viewer then reaches
`scipy.linalg._fblas`, whose DLL load fails. The screenshot establishes a fresh
import during teardown, but not the original reason the SciPy dependency could
not load. No dependency deletion, pin change or installation repair is inferred.

The entry point now retains a successfully imported viewer module for its later
cleanup. Unregister uses that reference or a module already present in
`sys.modules`. It never imports the viewer. If activation failed before the
viewer was imported, unregister can still remove entry classes/callbacks and
restore the captured preferences/environment. A later enable can retry activation
once the underlying dependency issue is absent.

This should remove the secondary cleanup failure shown in the screenshot.
The original native DLL-loading trigger remains unconfirmed. An installation
which genuinely cannot load SciPy still needs that underlying failure diagnosed.

## Reproduction and checks

The `failed-activation` phase of the maintained native checker injects an
ImportError for the viewer import, with the screenshot's `_fblas` message. It
does not remove or modify a DLL or scientific package. It exercises the actual
startup callback and Blender's addon disable path.

The original final ZIP fails this controlled check in `S45/p`: unregister makes a
second import attempt and cannot complete its entry cleanup. The fixture restores
its own leaked classes afterwards. The patched prototype passes **17 assertions**
for partial activation, cleanup without imports, preference/environment/class/
callback restoration, recovery after the controlled failure is removed and
cached cleanup after successful activation.

The complete `S45/q` run passes **53 assertions**: that 17-check regression,
24 disable/enable checks and six checks each for source handover and the legacy
installed route. All **385 protected files** remain unchanged. These establish
the cleanup fix, not reproduction of Rhys's original DLL-loading circumstances.

## Updated Windows candidate

**`6.0.0-beta.20261130.2` is ready for review**, built from source
`a180cb9657c857826818d4b3e62740d3867a6c85`. The directly installable ZIP is
`../Beta Release Testing/B4/d47/packages/frelled-6.0.0-beta.20261130.2-windows-x64.zip`
(159,653,364 bytes). Its SHA-256 is
`2b26bfc9fe85ba28ae9976d4ecb3751d6d930550746bb6e6e83726a1459757d6`.
The separate developer, source and legacy-setup companions are in the same folder.
[Build receipt](evidence/cleanup/build.json) and
[checksums](evidence/cleanup/SHA256SUMS.txt).

The **finished ZIP passes 53 focused native assertions** in `S45/r`: the
controlled failed-activation regression, successful cached cleanup,
disable/enable cycles and source/legacy startup paths.
[Native result](evidence/cleanup/windows.json).

A separate `S45/s` check installs the actual previous `.1` ZIP, configures it and
upgrades it to the actual `.2` ZIP in the same process. **All 11 assertions pass**:
Blender reloads the changed cleanup function, the new entry point retains its
viewer reference and the saved folder remains byte-identical without repeated
setup. [Actual-code upgrade result](evidence/cleanup/upgrade.json).

**27 delivery checks pass**, including exact source, inventories, wheel hashes,
companions and script-free layout. All **386 build-test protected files** and
**385 protected files in each native run** are unchanged. Dependency pins and
scientific code are unchanged. [Delivery audit](evidence/cleanup/delivery.json).
[No stock test Blender process remains](evidence/cleanup/processes.json).

The [old-ZIP negative control](evidence/cleanup/old-zip-failed-activation.json)
preserves the expected failure. The previous `.1` packages and all earlier evidence
remain intact. Rhys's original native DLL-loading trigger is still unconfirmed.
The next check is ordinary startup with the updated Windows extension. A full
Blender restart clears the preceding process's native-library state.

## Subsequent Windows review

Rhys confirms that disabling/re-enabling retains the working folder, save/reopen
preserves the full file state including regions and maps, spectral plots work,
existing launchers work and a complete restart works. He reports no recurrence
of the earlier intermittent error. These are manual checks on his machine, in
addition to the isolated automated evidence above. The original native DLL
trigger remains unidentified. The Windows candidate is ready for the planned
Linux follow-up rather than further broad Windows retesting.

## Related questions

Direct-install project saves deliberately omit generated CMD/SH launchers. The
normal route is to start Blender with FRELLED enabled and open the project's
`.blend` file. Source and isolated installed sessions retain their launcher
behaviour. Old launcher files still target their original installation/profile.

The developer ZIP remains separate. Following the bug fix, Rhys agrees to exact
upstream source links with verified internal archives retained as a fallback.
Routine duplicate source uploads are unnecessary. Continued access remains a
distribution responsibility. [LICENSING.md](../../LICENSING.md) records the agreed
approach. Builders have not been changed by this documentation decision. Users
do not need to download source companions to run the extension.
