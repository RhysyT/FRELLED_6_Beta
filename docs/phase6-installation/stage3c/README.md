# Phase 6, Stage 3C — offline non-Qt science-worker bundle

**16 November 2026: prepared and locally checked. Native Linux results pending.**
Rhys can transfer a ZIP by USB or another offline route. The handoff is
`../Beta Release Testing/Packages/FRELLED_Linux_Stage3C.zip`, containing its runner,
source snapshots, pinned wheels and [instructions](INSTRUCTIONS.txt).
Stage 3C is not complete until the native report is reviewed.

The final ZIP is **86,918,070 bytes (82.89 MiB)**, SHA-256:

`4524c1ea28e4ca89137d5a924322ccb6cf69b39e349b167801670dc84d443fa1`

## Scope and contents

This batch follows the passing [Windows/Mint lifecycle checks](../stage3b/README.md).
It tests representative libraries and actual scientific workers through the
existing runtime-location service, child bootstrap and ownership backend.
It does not install the full viewer or exercise Blender's extension manager.

The bundle supplies **22 unmodified pinned wheels**, retaining Stage 1 versions
and excluding NumPy and all four Qt distributions. It requires stock NumPy 2.3.4
and OpenImageIO 3.1.13.1 from the selected Blender, matching the
[native baseline](../linux-handoff/BASELINE_2026-11-16.md). Core module origins are
checked. Pinned `packaging` 25.0 may come from Blender's identical stock copy or
the private site, with its origin recorded.

Ten Linux binary wheels were fetched from version-specific PyPI metadata,
matching recorded filenames, sizes and SHA-256 values. Twelve compatible pure
wheels were reused from the verified cache. All Linux wheel tags fit this
probe's glibc 2.31 baseline. Native loading is still untested. The full release's
Qt dependency floor and package pins have not changed.

There are also **163 maintained viewer Python files**, two test programs and a
manifest. No supplied FITS, blends, projects, settings or durable image repository
is included. A separate Windows harness uses the recorded Windows wheels.
[stage3c_bundle.py](../../../tools/stage3c_bundle.py) builds the archives outside
Git. [stage3c_runner.py](../../../tools/stage3c_runner.py) verifies every supplied
file before using isolated Blender to discover bundled Python. Its controller
syntax supports Python 3.8, without claiming native 3.8 execution. Worker tests
use bundled Python 3.13 regardless of the controller interpreter.

## Isolation and extraction

All outputs use a fresh `Beta Release Testing` job beside the runner. A bundle
inside Blender's distribution is rejected. Blender resources, temporary files,
XDG/AppData directories, Astropy configuration/cache and Matplotlib configuration
are redirected explicitly. Background Blender disables embedded scripts and
network mode. The library probe disables IERS downloads.

The preparer checks wheel hashes and rejects traversal paths and symlinks.
Wheel roots and purelib/platlib data use a private import site. Other data is
retained under job-owned directories, without installing headers, man pages or
command wrappers into Blender. The Linux set has one such entry: fonttools'
man page. This is private import-test extraction, not a complete installer.
No pip or prefix edit occurs. Extracted Linux libraries total about 250 MiB.

The site uses the expected managed-wheel location under the private extension
resource root. Workers use unchanged `worker_command()` and `ProcessTree` APIs.
The driver checks that child work preserves Blender's existing import state.
Windows keeps its kernel cap and Linux retains its monitored process budget.

## Actual local checks

The final Windows run used the separate Stage 2 Blender 5.2.1 at
`Stage3C/FRELLED_Windows_Stage3C_Harness/Beta Release Testing/stage3c-6icz4ro9`.
All nine worker launches passed:

| Check | Windows result |
| --- | --- |
| Versions and origins | All 22 pins matched. Required stock/private roots, isolated child and no `bpy` verified |
| Library operations | FITS/Pillow roundtrips, SciPy filter, scikit-image contours/surfaces and HEALPix passed |
| Headless Matplotlib | Agg PNG generated without Qt |
| Actual exporter | 12 maps each in PNG8, PNG16, TIFF32 and EXR32. All 48 arrays exactly matched expected oriented values |
| Parallel PNG16 | Maintained spawn/export route completed with two requested workers |
| Actual levels worker | Automatic levels and celestial-WCS status passed |
| Actual particle worker | Exact two-row text and 59-finite-voxel FITS results passed |
| Scalar scratch | Removed after completed exports |
| Blender import state | Existing path/module identities retained. Probed libraries stayed in children |
| Preservation | Normal preference enumeration/hashes and 40 selected test-Blender metadata files matched |

The final Linux ZIP passed CRC checks and all **188 file hashes** matched its
manifest. Its runner/check programs equal the tested source. No Linux binary
was loaded on Windows. Final process enumeration found no test-installation
processes. This task changed only test tools/docs. Runtime science code, UI and
blends were untouched. No completed extension lifecycle, broad regression or
benchmark suite was repeated.

Evidence: [Linux ZIP receipt](evidence/linux-x64-bundle.json),
[manifest](evidence/linux-x64-manifest.json),
[download receipts](evidence/linux-x64-downloads.json),
[Windows receipt](evidence/windows-receipt.json),
[library checks](evidence/windows-library-checks.json),
[map verification](evidence/windows-verify-checks.json),
[preservation](evidence/windows-preservation.json) and [logs](evidence/logs).
Wheels, ZIPs, libraries and generated products remain outside Git.

## Next action and limits

Rhys should extract the Linux ZIP outside Blender, run its `README.txt` command
and return `LINUX_STAGE3C_REPORT.txt` even if it fails. Match the report to this
bundle and diagnose native import, worker-budget or I/O failures before marking
Stage 3C complete.

This does not test parity on supplied astronomical cubes, full animations, GPU
display, catalogue/survey services, Qt windows, installed viewers or macOS.
Qt/glibc compatibility, official packaging, platform launchers and working-folder
integration remain separate work.
