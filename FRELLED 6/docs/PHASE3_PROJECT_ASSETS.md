# Phase 3 — project-owned assets and disposable export index

**Historical storage contract.** Stage 27 replaces independent cube-PNG copies
with shared storage. See the [current storage report](../../docs/phase5-developer-tools/stage27/README.md).

18 October 2026. This is the first bounded Phase 3 implementation. The prior
version remains on `main`, at `pre-phase3-project-assets` (`45a6782`), with the
earlier `phase-2-complete` milestone (`56d07b7`). Development is on the local
`phase3-project-assets` branch. No Phase 3 changes were pushed to GitHub.

## Storage contract

Each project owns the generated files required by its viewer. `Assets/Cubes/`
holds completed scalar PNG exports, `Assets/Catalogues/` retains advanced-query
tables and manifests, `Assets/Surveys/` holds downloaded survey maps and
`Assets/Query links/` holds generated query pages. Packed generated Blender maps
remain in the blend. Existing `Regions/` and `Mbspect/` products remain managed
project outputs. Original FITS inputs and the shared Python installation remain
external dependencies.

`viewer/work_paths.py` supplies the disposable root. It defaults to the parent
workspace's `User Stuff/Testing/`, with an optional `FRELLED_WORK_DIR` environment
override. A root inside the maintained checkout is rejected. The directory is
created only when needed. Its children include:

- `Projects/<UTC timestamp and ID>/`: ordinary disposable projects created when
  display data is loaded without a chosen project folder.
- `Jobs/<operation>/<ID>/`: requests, results, worker logs and private job data.
- `Export index/`: small JSON location records. No image files live here.

Choose a wanted project outside this root, for example
`User Stuff/Projects/M33/`, using "Project folder" or "Save As". Close Blender
and workers before deleting the disposable root. Deleting it discards its test
projects too. Deleting only the export index never removes project assets.
FRELLED recreates missing working directories as needed. There is no automatic
pruning or cache-management UI in this implementation.

## Export reuse and failure handling

`asset_store.py` publishes a `bundle.json` only after the existing PNG/coverage
validator accepts an export. Completed bundles are immutable. New settings or
new projections produce new bundles, preserving earlier saved viewers. Partial
or failed exports without a completed manifest are not candidates for reuse.

The existing compatibility rules remain in `cache.py`: source path/size/mtime,
exporter compatibility, range, transfer encoding, shape and projection coverage.
The resolver considers local project bundles first, then valid indexed bundles.
A receiving project gets ordinary file copies, never a dependency on the source
project. Requested subsets can be copied without requiring unrelated damaged or
missing projections. Copied PNG bytes are unchanged. Reuse saves export work but
can duplicate disk storage between projects.

Bundle image filenames are local to their bundle. Loading a moved project
rebases those paths. Missing, stale or malformed index records are skipped.
Current-project bundles remain discoverable without the index and re-register
when used. Clearing the index can miss exports in unopened projects and cause
additional exports, but does not invalidate saved projects. No filesystem
shortcuts or hard links are used.

Atomic JSON publication uses short temporary filenames to avoid the Windows
path-length failure found during the longer M33 validation run. Interrupted
copies may leave extra destination files, but completed manifests are validated
before reuse. Existing conflicting files are never overwritten.

## Save, Save As and relocation

The FRELLED File-menu and Ctrl+S/Ctrl+Shift+S routes use the project save helper.
"Save As" opens a Blender file browser through `FRELLED_OT_save_project_as`.
Saving within the current project shares its assets. A target outside that
project receives copies of managed `Assets/`, `Regions/`, `Mbspect/` and `Movies/`, the
project README and recorded standalone spectral plots. Required legacy images
and catalogue-session files are adopted before saving. Separate projects receive
separate README identities. The original project is retained.

Project-owned references in scene manifests, saved property groups and images
are written relative to the destination blend, then resolved in memory on save
completion and loading. Runtime setup also resolves paths before checking image
availability. This handles trusted-startup ordering without spurious missing-image
messages. Ordinary input FITS paths are not redirected to generated assets.

Save Copy restores the live source file's ownership and references after writing
the independent copy. Native incremental filename handling is retained. Failures
restore the live scene's saved path state. Product collisions leave existing
destination files intact. Project changes and saves are blocked while relevant
jobs or plot windows are active. Generated trusted reopen launchers still point
to the shared installation, and user launchers suppress Python bytecode writes.

For scripted saves use `viewer.saving.save_project(filepath, copy=False)`, or
the `frelled.save_project_as` operator. A direct low-level
`bpy.ops.wm.save_as_mainfile` call remains Blender's raw file operation. It does
not perform FRELLED's project-copy step. Native file associations, arbitrary
user-added Blender resources and installed code are not bundled into projects.

Changing "Project folder" adopts the loaded viewer's assets and changes future
output routing. It retains earlier analysis products in their previous location,
as before. Use "Save As" to copy the managed project structure together.

## Validation and evidence

Retained evidence is in [docs/phase3-project-assets/](../../docs/phase3-project-assets/).
The retained reports record 34 integration assertions, 10 standalone storage
assertions and 5 GUI assertions, all passed. The GUI
screenshots show the reopened multi-volume viewer, its Save As browser and the
saved independent project. No supplied FITS files or normal user preferences
were changed. The template blend remains unchanged.

`tools/check_phase3_projects.py` uses actual export workers, controlled tiny cubes
and the supplied M33 cube. It checks encoded pixel values, cross-project reuse
without export, source-project and entire scratch-root deletion, independent
Save As/Save Copy, multi-volume reopen and texture decoding, project movement,
real Quick Mbspect output preservation, destination collisions and incremental
saving. `tools/check_asset_store.py` checks partial reuse, source/range/exporter
mismatches, invalid index records, immutability and working-root protection.

`tools/run_phase3_checks.ps1` creates a new external validation run. Its default
mode runs background checks. `-Gui` reviews a successful kept viewer in an
isolated GUI, exercises cancellation and executes a real project save through
the file browser. It asserts the configuration location before creating isolated
preferences, disables preference autosaving and places session temporary files
inside the run. Windows multiprocessing needs execution outside the restricted
sandbox. The GUI process exits successfully with a small Blender allocation
notice at shutdown (7 blocks, 0.000832 MiB). This notice was not investigated
as part of storage work.

Historical scripts under the old tools/work trees are not automatically safe to
run as a generic regression suite. Some retain their original output locations
and expect earlier fixtures. Adapt the particular script to the external working
helper before reuse. Historical evidence and reference/source notices were not
moved or deleted. No broad scientific-parity, performance, network-provider or
packaging/release suite was rerun. Those limits remain distinct from the actual
storage, worker, numerical-encoding and GUI checks above.
