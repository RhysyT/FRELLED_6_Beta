# Phase 6, Stage 1 — release-readiness audit

Checked **15 November 2026**, against source `2e130a6` and the existing external
Blender 5.2.1 Windows installation. Stage 1 is complete as an inventory and
feasibility audit. This is not a successful clean installation or a supported
cross-platform release.

## Outcome and recommendation

All **27 distributions** in the conservative runtime dependency closure have
non-yanked candidate wheels for CPython 3.13 on Windows x64, Linux x64 with glibc
2.34, and macOS ARM64 on macOS 13. No version exception was needed at this metadata
stage. The current Windows environment loaded all **14 inspected module paths**
in both standalone Python and background Blender without an import failure.

The main obstacles are application packaging, Windows-specific worker supervision,
and development path/startup assumptions. No scientific algorithm change appears
necessary from this audit. Native Linux/Mac loading and behaviour remain untested.

**Recommended next assignment: Stage 2, a Windows-only extension packaging
experiment in disposable isolated user resources.** Prove library imports and an
external Python worker before undertaking the full portability work. Keep the
installed scientific environment intact. See the bounded experiment below.

## Proposed initial support targets

Retain **Blender 5.2.1 LTS**, build `9e2066aef7ef`, as the first candidate baseline,
using its **CPython 3.13.13**. The external development environment currently uses
NumPy 2.3.4. This audit did not compare it with a freshly extracted stock Blender.
Do not silently switch Blender or NumPy versions when constructing the candidate.

| Target | Proposed minimum / reference setup | Evidence and limits |
| --- | --- | --- |
| Windows x64 | Windows 10 1809+ or Windows 11, official 5.2.1 ZIP and isolated user resources | Current imports checked on Windows 10 build 19045. No clean-install exercise yet. |
| Linux x64 | glibc 2.34+, graphical desktop and Qt runtime system libraries. Prefer a tester's maintained Ubuntu 22.04/24.04 installation as a reference. | 27/27 wheel candidates at this floor. Native libraries, display plugins, GPU and Blender Python layout untested. |
| macOS ARM64 | Apple Silicon, macOS 13+, official 5.2.1 DMG | 27/27 wheel candidates at this floor. Tester architecture, native libraries, launching and permissions untested. |

These are proposed targets, not newly established minimum hardware specifications.
Blender's own GPU, CPU-instruction and driver requirements still apply. Its
[5.2 download directory](https://download.blender.org/release/Blender5.2/) lists
5.2.1 Windows x64/ARM64, Linux x64 and macOS ARM64 packages. It does not list an
Intel Mac build. Blender officially
[removed Intel Mac builds from 5.0 onward](https://forum.blender.org/t/deprecation-and-removal-of-macos-intel-builds-in-blender-5-0/38835).
Our earlier general discussion of Intel Mac wheels does not establish a viable
Intel Mac release for this Blender baseline.

Linux glibc 2.34 is set by the installed **PySide6 6.11.2** wheel family, rather than
by Blender's lower general glibc requirement. macOS 13 is also sufficient for the
matching Qt wheels. Windows 10 1809+ follows
[Qt 6.11's documented support](https://doc.qt.io/qtforpython-6.11/overviews/qtdoc-windows.html).
An older Linux distribution would need a deliberate dependency/build decision,
not merely a different ZIP filename. Windows ARM64, Linux ARM64, Intel Mac and
WSL are outside the proposed first validation matrix.

## Dependency and size findings

The [dependency report](DEPENDENCIES.md) distinguishes the nine additional direct
runtime distributions, Blender modules, transitive packages and developer extras.
The exact conservative pins are in [runtime-pins-observed.txt](runtime-pins-observed.txt).
They are observations, not an approved installer lock or instruction to install
into the current Blender.

PySide6 accounts for much of the payload. The matched wheels' compressed sizes
give these lower bounds at the proposed compatibility floors:

| Platform | Full 27-package closure | If the unneeded Qt Addons/metapackage can be omitted |
| --- | ---: | ---: |
| Windows x64 | 322.9 MiB | 161.9 MiB |
| Linux x64 | 342.3 MiB | 174.8 MiB |
| macOS ARM64 | 502.4 MiB | 185.1 MiB |

These sums exclude FRELLED resources and Blender itself, include the observed
NumPy wheel, and are not final ZIP or installed sizes. The reduced column is an
unverified packaging proposal at the **same library versions**, not a feature
removal. Source imports use Qt Core, Gui and Widgets, supplied through Essentials.
The full `PySide6` metapackage also requires Addons. Do not retain that metapackage
while silently omitting its declared dependencies. A reduced root set would use
unmodified Essentials and shiboken wheels and needs a genuine isolated test.
[Qt's package split](https://doc.qt.io/qtforpython-6/package_details.html)
documents this distinction.

## Required changes and bounded follow-up

The [portability audit](PORTABILITY.md) gives source locations and priorities.
The principal groups are:

1. **Extension layout and dependency discovery.** The development blend imports
   top-level `viewer` from neighbouring directories. Installed extension code and
   external workers need deliberate package/resource discovery, without changing
   Blender's global module paths. Check NumPy reuse and Qt packaging first.
2. **Process lifecycle on Linux/Mac.** Windows Job Objects, Windows multiprocessing
   startup and animation process tokens need platform equivalents while retaining
   cancellation, process limits, parent-death cleanup and PID-reuse protection.
3. **Launch and storage locations.** Centralise executable discovery, separate user
   resources, first-run working root, settings and internal jobs/logs. Adapt saved
   project launchers and installation-directory guards. Preserve durable assets.
4. **Release resources and defaults.** Include the template, help, HTML/JS, plotting
   resources and animation API/examples. Clear development scene path state in
   a newly built release template. Fresh-user survey source defaults are already
   enabled in source, but have not yet been checked in a release installation.
5. **Official-listing preparation.** No manifest or release licence is present.
   Declare file/network use, respect Blender's online-access setting and review
   registration effects on other panels before official submission. Treat VR as
   the existing optional feature, not a cross-platform promise from this audit.

No fixes in these groups were made during Stage 1. Guarded Windows enhancements
are distinguished from actual blockers in the detailed report.

## Stage 2 experiment to assign next

Use a disposable extension repository/configuration and a clean, separately
extracted Windows Blender 5.2.1 candidate, without modifying the established
development installation or normal user preferences.

- Compare stock Python, NumPy and OpenImageIO versions/paths with these observations.
  Reuse Blender's NumPy where it matches the intended baseline. Any discrepancy
  should be reported before choosing a different pin.
- Build a minimal valid extension using the recorded versions. It should import
  the scientific stack and run one small external Python worker using Blender's
  interpreter and the intended dependency paths. It need not yet be the full viewer.
- Separately prove that Essentials plus shiboken supplies the existing Qt plotting
  imports and a small actual plot window, without Addons. Do not remove packages
  from the current installation to test this.
- Check repeated starts, enable/disable, safe removal and that only the isolated
  resources are affected. Establish how the future full viewer and its reopened
  projects will find installed code.

Retain the default working scientific algorithms, UI and project contracts.
After this experiment, recommend the smallest Stage 3 worker/launcher change
batch. Linux and Mac testers need not run the unported source as an installer yet.

## Checks actually performed

- Parsed 168 maintained runtime/example Python files. All imports were classified,
  including dynamic import sites. Recorded 61 installed distribution metadata
  entries. Runtime requirement/version checks found no declared conflicts for
  the three proposed target marker environments.
- Queried PyPI's version-specific JSON endpoints for the 27 runtime distributions
  plus the optional developer `h5py` and legacy-check `spectral-cube` roots.
  Recorded filenames, sizes, hashes, upload dates, Python constraints and yanked
  flags. **Downloaded no wheels and installed nothing.** Re-evaluated the cached
  metadata at Linux glibc 2.34 and macOS 13, rather than assuming newest-OS support.
- Loaded 14 module paths in standalone Blender Python, then in factory-startup
  background Blender with an asserted isolated configuration, offscreen Qt,
  Matplotlib Agg/cache isolation and automatic scripts disabled. No windows were
  opened and the viewer was not registered.
- Inspected the existing master blend read-only. Its embedded startup matches the
  authoritative source. Its saved scene contains a development-specific code-root
  path, recorded for removal in a future release copy. No blend/preferences save
  was performed. Source fingerprints and template hash are retained.

No clean installer, Linux/Mac execution, scientific comparison, renderer, capacity
test, live survey query or regression suite was run. The existing full regression
evidence remains valid for its recorded development configuration, not a substitute
for the later release checks.

## Evidence and reproducibility

The reusable [audit tool](../../../tools/audit_release_readiness.py) runs with the
existing Blender standalone Python and an explicit output directory. It does not
import the viewer or install dependencies. Its modes are:

- Default: metadata/import classification, observed pins and source-location audit.
- `--wheels`: fetch PyPI release metadata and evaluate compatible filenames.
- `--cached-wheels`: re-evaluate retained metadata without network access.
- `--prepare-probe`: create isolated config/cache paths via `work_paths` beneath
  an explicitly set disposable `FRELLED_WORK_DIR`.
- `--import-probe`: load the inspected libraries in standalone Python.
- `--blender-probe`: inspect the master and imports in Blender. Use factory startup,
  autoexec disabled, `BLENDER_USER_CONFIG` from preparation, disabled bytecode writes,
  `MPLBACKEND=Agg`, isolated `MPLCONFIGDIR` and `QT_QPA_PLATFORM=offscreen`.

Retained outputs:
[environment and dependency edges](environment.json),
[wheel metadata and candidate matches](wheel_availability.json),
[source sites and SHA-256 fingerprints](source_audit.json),
[standalone imports](standalone_imports.json),
[Blender imports](blender_imports.json),
[template/Blender probe](blender_probe.json),
and [Blender log](blender_probe.log).

The dependency closure evaluates **installed Windows distribution metadata** with
each target's markers. It is not a fresh solver run or inspection of every
platform wheel's internal metadata. Wheel names/hashes do not prove native loading,
OS system libraries, Qt display plugins, graphics support or behavioural parity.
Those are explicit Stage 2/3/6 checks, not reasons to claim Stage 1 installation
success. In particular, confirm the Linux desktop libraries and Mac code-signing /
launch behaviour on actual target machines.
