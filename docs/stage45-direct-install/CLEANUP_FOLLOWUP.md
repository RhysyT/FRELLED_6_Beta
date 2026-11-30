# Stage 45 — startup/import-failure cleanup follow-up

30 November 2026. Rhys reports that the direct-install extension loads cubes,
resolves sources, performs basic visualisation and declares project folders
successfully in his quick Windows check. He also observes normal startup after
uninstall. An intermittent error appeared while opening Blender. He cannot say
whether that opening used a launcher or the executable directly.

## Observed failure and bounded fix

His combined screenshot shows `addon_utils.disable` calling the installed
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

An updated Windows candidate, `6.0.0-beta.20261130.2`, will be built in
`../Beta Release Testing/B4/d47/` and checked against the same regression and
handover paths. The previous `.1` packages and all original evidence remain intact.

## Related questions

Direct-install project saves deliberately omit generated CMD/SH launchers. The
normal route is to start Blender with FRELLED enabled and open the project's
`.blend` file. Source and isolated installed sessions retain their launcher
behaviour. Old launcher files still target their original installation/profile.

The developer ZIP remains separate. No publication or source-delivery policy is
changed by this bug fix. [LICENSING.md](../../LICENSING.md) currently requires the
release, developer and third-party-source downloads to remain available together.
An upstream-link strategy would need a deliberate policy revision and exact
matching sources, with continued availability addressed. Users do not need to
download these source companions to run the extension.
