# Stage 3D — Mint native-window diagnosis and private cursor follow-up

**17 November 2026: the Mint imports and offscreen spectrum checks passed. The
native X11 plugin aborted before creating a window because `libxcb-cursor.so.0`
was missing. A small offline follow-up is prepared. Its native result is pending.**

## Returned evidence

The [original report](evidence/LINUX_STAGE3D_QT_REPORT.txt) is retained verbatim.
Its Qt and Stage 3C manifest hashes match the supplied Linux bundles. The host
reported X11 with DISPLAY set, Linux x86_64 and glibc 2.31. Matched Qt 6.9.3
imports succeeded from the private dependency site. QtCore's dependencies all
resolved. The unchanged spectrum window passed its offscreen controls, region
state, Y limits, aspect, QtAgg drawing, PNG/PDF exports, Save As with a substituted
file choice, and Qt-managed chooser show/cancel checks.

The desktop attempt exited with code 134. Qt's plugin log names the missing
`libxcb-cursor.so.0`, and `ldd` lists that same missing library twice with no other
unresolved dependency. This explains why no window appeared: offscreen mode does
not display a desktop window, and the subsequent native plugin could not load.
It does not establish that every later desktop operation will work once the
library is supplied. OS-native dialogs remain untested.

The report records unchanged normal preferences, all 36 checked Blender metadata
files and the Stage 3C bundle. The [diagnostic receipt](evidence/linux-diagnosis.json)
records report hashes and the bounded assertions used in this review.

## Private library candidate

Qt's [X11 requirements](https://doc.qt.io/qt-6.8/linux-requirements.html) list
xcb-cursor as a dependency. The follow-up uses Ubuntu's unmodified amd64
`libxcb-cursor0` **0.1.1-4ubuntu1** binary, verified against the size and SHA-256
in its [official package metadata](https://packages.ubuntu.com/jammy/amd64/libxcb-cursor0/download).
The original 10,538-byte package has SHA-256
`c9b5d1ad4af57397b1bd77e0a92750e34419def134c0282a0836ae9efc07cf64`.

Inspection identifies ELF64 AMD64, SONAME `libxcb-cursor.so.0`, and a highest
declared GLIBC version of 2.8, below the workstation's 2.31. Its five declared
dependencies (`libxcb-render-util.so.0`, `libxcb-render.so.0`, `libxcb-image.so.0`,
`libxcb.so.1`, `libc.so.6`) already resolve in the returned report. These facts
support testing this binary on that host. Windows cannot establish Linux loader
or desktop success. The provenance package and copyright notice travel in the
bundle. The package is never installed.

## Tomorrow's bounded check

Transfer `../Beta Release Testing/Packages/FRELLED_Linux_Stage3D_Cursor.zip`:
**27,686 bytes**, SHA-256
`e2cc30a30c3ee1c6762cda23cb7308931634d346320d6cec6b6b9d1fcfa9ef1f`.
Follow the [ASCII instructions](CURSOR_INSTRUCTIONS.txt). Keep both previous
bundles and the failed Qt job intact. No large dependency transfer is needed.

[stage3d_cursor_bundle.py](../../../tools/stage3d_cursor_bundle.py) verifies and
unpacks only the known library and licence files from the official package.
[stage3d_cursor_runner.py](../../../tools/stage3d_cursor_runner.py) verifies both
previous manifests and their files, then selects the old Qt job with passing
6.9.3 imports/offscreen results. It reuses that dependency site as an import
source, without extracting wheels again. All new outputs use a fresh job beneath
the follow-up folder's `Beta Release Testing` directory.

The new library is copied into that job. `LD_LIBRARY_PATH` is prefixed only for
the standalone test driver and its owned worker, after isolated Blender runtime
discovery. The runner checks that `ldd` resolves the cursor library to that exact
private path with no missing entries, then runs the previous native window probe
through the maintained bootstrap and process ownership service. The window
should close automatically. The report includes loader diagnostics, native
results/logs, preference and stock-metadata checks, hashes of nine selected old
Qt files, and verification that the prior bundles are unchanged.

There is no apt, pip, sudo, ldconfig, shell-profile edit or OS installation.
Accepted release pins, the established Blender setup and viewer source are
unchanged. This is an isolated compatibility experiment, not a production
dependency policy or an adopted older Qt support line.

## Preparation checks actually run

The [seven preparation checks](evidence/cursor-preparation.json) passed on Windows:
official package hash/control/ELF inspection, malformed archive and architecture
rejection, child library-path construction, selection of the passing old candidate
over a different version, bundle hashes/unmodified library, final ZIP CRCs/member
hashes, and Python 3.8 controller syntax. A Windows fixture initially exceeded
MAX_PATH. The fixture now uses the established extended-path policy, and the
rerun passed. This affected only local preparation, not the Linux failure.

The [manifest](evidence/cursor-manifest.json) and
[bundle receipt](evidence/cursor-bundle.json) retain exact package provenance.
No native Linux execution of this follow-up has occurred. No completed science,
packaging, lifecycle or benchmark suite was repeated. Next evidence required is
`LINUX_STAGE3D_CURSOR_REPORT.txt` and any visible layout feedback from Mint.
