# Phase 6, Stage 3A — runtime locations and child bootstrap

Implemented and checked on **Windows x64, 15 November 2026**. This completes the
bounded Stage 3A assignment. It does not establish Linux/macOS operation or finish
Stage 3's launchers, working-folder selection or installed-viewer integration.

## Change

[runtime_locations.py](../../../FRELLED%206/viewer/runtime_locations.py) is the
shared read-only service for the installation root, resources, bundled Python,
managed dependency sites and scientific-worker argv. Python comes from the running
Blender's `sys.prefix/bin`, with a clear failure if absent and no PATH fallback.
The non-Windows executable names are candidates pending native validation.
Resources resolve relative to the authoritative installed/source module. Paths
escaping the installation are refused. Catalogue/panel help uses this resource
lookup without changing help contents.

Blender 5.2's managed dependency path is discovered beneath
`bpy.utils.user_resource('EXTENSIONS')` using the running Python major/minor
version. A missing managed site is valid for the existing development layout,
whose dependencies already belong to bundled Python. Windows extended-path
spelling is preserved. No directories are created and no dependencies are
installed by this service. This layout must be reviewed if Blender changes it.

[worker_bootstrap.py](../../../FRELLED%206/viewer/worker_bootstrap.py) runs under
bundled Python with `-I -B` (plus `-u` for the spectrum worker). It adds explicit
managed sites using `site.addsitedir()` inside the child only. It prepares the
worker's sibling import path and executes its real script as `__main__`, retaining
the script identity and import paths required by Windows multiprocessing spawn.
The Blender-only viewer initializer is not executed in these scientific children.

For a contained launch, the bootstrap waits for `FRELLED_START` before loading
managed `.pth` files or worker code. Existing worker gates share the already-read
handshake through the bootstrap module, without replacing stdin. Direct worker
entry points still read their own handshake. The exporter wrapper also carries
the explicit dependency sites through its own contained relaunch.

Cube export/levels, image recovery, particle reads, surveys, basic and advanced
catalogue queries, both remote-cleanup routes, spectrum jobs and navigation name
lookup now use the shared command builder. Animation preparation uses the shared
interpreter lookup. Navigation retains its existing single-process timeout/kill
behaviour. All existing Job Object launch sites retain their process caps,
diagnostics, cancellation and shutdown ownership. `process_tree.py`, science
algorithms, saved blends, startup scripts and user-facing controls were unchanged.
Generated animation/project launchers and Blender graphics workers remain for
later integration batches.

## Checks actually run

[check_stage3a_runtime.py](../../../tools/check_stage3a_runtime.py) ran against
the clean Stage 2 Blender 5.2.1 installation and its retained extension libraries.
No downloads, package installation/removal or extension lifecycle checks ran.
All generated profiles, fixtures, FITS/images and logs are under
`../Beta Release Testing/`. The final job is
`Work/Jobs/stage3a-runtime/5c6944dd6a034eaa8c636d9c92f5fde8`.

| Focused check | Result |
| --- | --- |
| Syntax parsing of viewer modules | Passed, without writing bytecode |
| Bundled interpreter and installed help resource lookup | Passed, including resource-escape and missing-interpreter rejection |
| Managed-site discovery | Passed with Stage 2's extended Windows path |
| Child imports of eight scientific entry points | Passed without executing their UI/network mains |
| Child origins and isolation | Stock NumPy/OpenImageIO and managed scientific/Qt packages observed. `-I -B`, no `bpy`, and ignored injected PYTHONPATH verified |
| Two-worker FITS export | Passed for a synthetic 3 × 4 × 5 cube. All three XY slice arrays exactly matched the existing oriented PNG16 encoder. Two pool PIDs observed. Scalar scratch removed |
| Standalone exporter wrapper | Passed with the same managed sites and two-worker export |
| Real Blender `jobs.launch` and release | Levels worker completed. Release left no owned active processes |
| Particle worker | Two-row table read and exact array comparison passed |
| Spectrum script/parser | Real entry point loaded and `--help` exited successfully. Unbuffered flag retained |
| Development layout with no managed site | Standard-library worker ran successfully with no added dependency directory |
| Active-process cap | An extra simultaneous process was refused |
| Containment handshake | `.pth` and target code remained blocked before the token. EOF failed closed |
| Cancellation and job-handle close | Coordinator and its child both exited for explicit stop and handle close |
| Abrupt owner death | Killing the owner stopped both its coordinator and descendant without Python cleanup callbacks |
| Blender import state | Existing `sys.path` and module identities unchanged by discovery/launch/bootstrap work |
| Protected files | Before/after enumeration and hashes matched for 295 runtime, blend, Roadmap, established-distribution metadata and normal-config files |

See [checks and module origins](evidence/checks.json),
[protected-file receipt](evidence/preservation.json) and [logs](evidence/logs).
The protected snapshot starts after the intended source edits and verifies that
the checks did not mutate that source or the established setup. It is not a full
disk/registry snapshot. Final process enumeration found no processes executing
from the beta test installation.

Three initial harness failures are retained in the log directory: the import
fixture omitted the worker sibling path, the status-property fixture omitted its
dependent RNA type, and a proposed assertion incorrectly equated lifetime job
process totals with simultaneous pool size. The latter was corrected to verify
the actual pool PID list and active-process-cap refusal separately. These were
test-harness corrections, not additional application bug fixes.

No full regression suite, real Qt window interaction, online query, image recovery
transaction, full installed viewer or native Linux/macOS check ran. Stage 2's
completed packaging checks were not repeated. No benchmark was repeated.

## Next assignment

Recommend a separate Stage 3B for POSIX process groups/owner-death behaviour,
guarded multiprocessing and animation process identity. Linux access is useful
for that work and subsequent native checks, but was unnecessary for Stage 3A.
macOS still needs native checks and confirmation of Apple Silicon hardware.
Dedicated platform launchers, isolated resource selection, first-run working
folders, saved-project launchers and the installed-viewer lifecycle come later.
