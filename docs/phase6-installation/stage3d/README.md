# Phase 6, Stage 3D — Qt compatibility audit and candidate

**18 November 2026: the bounded Windows/Mint Qt compatibility experiment passed.
The private cursor library resolved Mint's native X11 blocker, and Rhys reports
a normal spectrum window. No accepted release pin has changed.** See the
[native result and handoff](NATIVE_RESULT_2026-11-18.md) and
[earlier diagnosis](NATIVE_CURSOR_2026-11-17.md).
The experiment tests a
matched **PySide6 Essentials/shiboken 6.9.3** pair against the unchanged spectrum
window and Stage 3C dependencies. The accepted 6.11.2 installation is untouched.

The offline handoff is `../Beta Release Testing/Packages/FRELLED_Linux_Stage3D_Qt.zip`,
**97,709,330 bytes (93.18 MiB)**, SHA-256:

`b0dd60bcb2aaeafd1b1ed1b5298e7a30930b7917f39c2def51b222848e26d43c`

It contains two Qt wheels and three small files. It reuses the extracted,
verified Stage 3C bundle read-only. Follow the [instructions](INSTRUCTIONS.txt).

## Metadata audit

Version-specific official PyPI metadata and latest stable patches in the audited
6.8-and-newer release lines were examined. The [retained audit](evidence/qt-audit.json)
records URLs, requirements, wheels, sizes and hashes for both packages. The
selection is a compatibility experiment, not a release-maintenance decision.

| Audited version | Python 3.13 accepted | Linux x64 wheel glibc floor | Fits Mint's 2.31 |
| --- | --- | --- | --- |
| 6.8.3 | Yes | 2.28 | Yes |
| 6.9.3 | Yes | 2.28 | Yes, selected candidate |
| 6.10.3 | Yes | 2.34 | No |
| 6.11.2 (accepted pin) | Yes | 2.34 | No |
| 6.11.3 | Yes | 2.34 | No |
| 6.12.0 | Yes | 2.34 | No |

The selected [Essentials metadata](https://pypi.org/pypi/PySide6-Essentials/6.9.3/json)
requires Python `>=3.9,<3.14` and exactly `shiboken6==6.9.3`.
The [matching shiboken metadata](https://pypi.org/pypi/shiboken6/6.9.3/json) provides
the same Python range and glibc 2.28 x64 wheel target. Both use CPython's stable
ABI. They are candidates for Blender's Python 3.13.13 and the reported Mint host.
Wheel tags do not establish successful native GUI loading. This older release
line has not been adopted, and the supported OS baseline is unchanged.

Qt's [X11 dependency documentation](https://doc.qt.io/archives/qt-6.9/linux-requirements.html)
lists additional native libraries for the xcb platform plugin, including cursor,
keyboard and font libraries. The probe collects `ldd` results for QtCore and xcb
when available, then attempts the real desktop plugin in a separate process.
Missing libraries or plugin failures become report evidence. No apt/sudo action,
OS update, system-library copy or fallback platform is silently applied.

## Experiment and isolation

[stage3d_qt_bundle.py](../../../tools/stage3d_qt_bundle.py) downloads unmodified
matched wheels into the external cache after hash verification. It builds separate
Linux and Windows experimental archives. Only test tools/docs changed.

[stage3d_qt_runner.py](../../../tools/stage3d_qt_runner.py) verifies the Qt files,
the exact accepted Stage 3C manifest and all 188 base files before use. It reuses
the verified base controller and extraction helper. All 22 science wheels and the
two Qt wheels are extracted into a fresh private job. No science functional
checks are repeated, no prior test site is modified, and pip is not invoked.

The resource isolation from Stage 3C is retained, including explicit Astropy and
Matplotlib paths and private Windows extended-path extensions. Inherited Qt/QML
settings are cleared only in child environments. Qt settings use a unique test
application identity and job-owned INI path. GUI probes disable Linux core dumps
within their own process. Blender's existing imports remain unchanged and Qt
executes outside Blender through the maintained command/ownership services.

[stage3d_qt_checks.py](../../../tools/stage3d_qt_checks.py) checks private module
origins and matched runtime versions, then exercises offscreen and native modes.
On Linux it selects xcb when DISPLAY is present, or Wayland when only its display
is available. A native result must identify a desktop plugin. Offscreen success
is recorded separately and cannot establish native GUI success.

The actual `SpectrumWindow`, renderer and Save As implementation come from the
unchanged Stage 3C source snapshots. The input is a small synthetic demonstration
spectrum, not a new extraction/parity test. The OS file-choice return is replaced
only while calling Save As. A separate Qt-managed file chooser is shown/cancelled.
**OS-native file dialogs remain untested.** The native spectrum window remains
visible briefly and then closes automatically without requiring clicks.

## Local checks actually run

The Windows candidate ran in isolated Blender 5.2.1 and bundled Python 3.13.13.
The final job is
`Stage3D/FRELLED_Windows_Stage3D_Qt_Harness/Beta Release Testing/stage3d-qt-w7p67n0g`.
All three modes returned zero: imports, offscreen and native `windows` platform.
Checks passed for region option state, toggles, Y limits, aspect controls, QtAgg
canvas draw, PNG/PDF exports, the Save As route with substituted file choice,
and the Qt-managed file chooser. These exercise Qt 6.9.3 with the retained
Matplotlib 3.11.1 dependency, without changing scientific or window source.

The [native screenshot](evidence/native-spectrum-window.png) and
[exported plot](evidence/spectrum-export.png) were visually inspected. The curve,
axes, annotations and controls were readable without obvious clipping. The long
status-bar path is naturally shortened. No UI/layout adjustment was made.

All 188 base files remained unchanged. Normal Blender preference checks and 40
selected stock metadata files matched before/after. The Linux archive passed CRC
and all five member hashes matched. Final process enumeration found no processes
executing from the test installation. No completed lifecycle, science-worker,
extension lifecycle or benchmark suite was repeated.

Evidence includes the [Windows receipt](evidence/windows-receipt.json),
[import origins](evidence/windows-imports.json),
[offscreen result](evidence/windows-offscreen.json),
[native result](evidence/windows-native.json),
[Linux manifest](evidence/linux-x64-manifest.json),
[Linux package receipt](evidence/linux-x64-bundle.json) and [logs](evidence/logs).
Downloads, wheels, private libraries and ZIPs remain outside Git.

## Next action and release decision

The returned [cursor report](evidence/LINUX_STAGE3D_CURSOR_REPORT.txt) passed:
native xcb, no missing plugin dependencies, private cursor-library resolution,
controls/exports and preservation checks. Rhys's visual feedback reports a normal
window. See the [assessment and next assignment](NATIVE_RESULT_2026-11-18.md).
The brief additional window is consistent with the deliberate file chooser test.
Its identity is not established by the report, and no second-spectrum defect is
established. No repeat is requested.

Stage 3D is complete for this bounded experiment. A release Qt version/support
decision remains open. The result does not change the 6.11.2 pins or establish
maintenance coverage for an older Qt line. The recommended next bounded scope is
isolated full-viewer startup and a real FITS-to-spectrum integration probe. Keep
candidate integration separate from any production dependency exception until
explicitly accepted.

Full viewer startup, native OS dialogs, real scientific extraction/Qt interaction,
animation rendering, platform launchers, working folders, installed extensions
and macOS retain their separate scopes.
