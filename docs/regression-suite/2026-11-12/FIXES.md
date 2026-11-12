# Regression fixes — small batches

Rhys authorised investigation and corrections in small batches after the
[full regression run](README.md). No user input is currently needed.

## Batch 1 — particle snapshot converter

The converter loaded `particle_io.py` under an unrelated standalone module name.
The reader now imports the package-relative `safety_policy`, so conversion failed
before checking any generated FITS table. This was a converter bug, not an
outdated scientific expectation.

`tools/convert_gadget_particle_snapshot.py` now imports the authoritative reader
through a private package namespace pointing at the viewer source directory.
Relative imports work without executing Blender-dependent `viewer/__init__.py`.
An existing Blender `viewer` package is preserved. Conversion, sampling, scientific
values and output checks remain unchanged.

The maintained `particle_images` check now also invokes the actual converter CLI
with the ordinary bundled scientific Python, checks the requested sample count
and verifies that conversion preserves the active Blender viewer package.

Validation: **30 assertions passed**, including complete/sample conversion,
standalone CLI, all 5,633,920 finite M33 voxels, appearance mappings, save/reopen,
native point-cloud count and SPH image-data reuse. The 846,080 non-finite/blank
voxels were reported separately. No viewport pixel claim is inferred from these
background checks. The inventory audit and Git whitespace check also passed.

Evidence: [runner result](batch01-results.json),
[assertion report](batch01-particle-images-checks.json).
Disposable outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/518b027ff9ad/`.

This resolves one previously failing entry. Combining this focused result with
the preceding recorded outcomes gives **163 passed, 10 failed, none blocked**.
The complete profile has not been repeated after this fix. Next batch: investigate
SPH failed-load state before the separate GPU-depth issue. Remaining failures
are listed in the original report.

## Batch 2 — SPH invalid-radius recovery assertion

The failed `stage21_sph` assertion expected invalid radii to unload a valid source.
The [accepted 2 November recovery behaviour](../../phase4-particles/stage25/millennium/README.md)
deliberately retains successfully read rows when display preparation fails.
Particles stay hidden with an error, and changing the size choice to Custom
recovers immediately from memory. Actual source-read failures still unload.
The dedicated `particle_recovery` check already enforces this contract.

Only `tools/check_stage21_sph.py` changed. It now checks retained source state,
zero displayed particles, the negative-radius diagnostic, absent renderer/bounds,
and immediate Custom recovery using the same source object and correct packed
sizes. Explicitly selecting negative radii must still fail loading and suppress
the display. The temporary diagnostic print was removed. No application change
was needed, and the radius validation was not relaxed.

Focused validation: **36 SPH assertions and 22 particle-recovery assertions
passed**, two runner entries with no failures or blocked entries. These include
missing-file cleanup, repeated sharp/SPH recovery without rereading, worker
handoff, saved state and component cleanup.

Evidence: [runner result](batch02-results.json),
[SPH assertions](batch02-sph-checks.json),
[recovery assertions](batch02-recovery-checks.json).
Disposable outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/3c9da1d62167/`.

Latest recorded outcomes are **164 passed, 9 failed, none blocked**. The complete
profile was not repeated. Rhys explicitly requested deferring it until all the
initial failures are resolved. Next: the separate SPH GPU-depth failure.

## Batch 3 — SPH viewport fixture timing

The diagnostic rerun showed the depth capture contained a loaded red SPH halo
but an unloaded green foreground component with no renderer. The fixture started
two asynchronous particle loads in one timer step. The loader accepts one active
job, so the second request did not install the foreground component. Capturing
while a job was pending could also sample the scene before loading completed.
This did not establish a renderer depth defect.

Only `tools/review_stage21_sph.py` changed. It now sequences the dependent loads,
waits for active jobs and requested viewport captures with a 30-second deadline,
and records captured component state for failure diagnosis. A later switch from
the single-point source to a sequence also completes before the new source is
chosen, avoiding a stale worker result. The five-column halo fixture explicitly
selects its radius column before setting the multiplier. Its current default is
Custom, which otherwise gives the wrong demonstration size.

The original pixel thresholds and all 20 assertions are retained. No renderer
or other application code changed. The complete viewport check passed, including
radial fade, opacity, overlap, sharp-particle and opaque-geometry depth, 10,000-row
sequence playback, mixed native/GPU components, undo/redo, demo saving and GPU
state restoration. The foreground centre measured `[0, 1, 0]`. The occluded rear
halo contribution measured `[0, 0, 0]`. The depth and frame-100 images were
visually inspected. The fixture prerequisite also passed, giving two successful
runner entries.

Evidence: [original capture diagnosis](batch03-capture-diagnosis.txt),
[passing runner result](batch03-results.json),
[20 viewport assertions](batch03-viewport-checks.json),
[pixel values](batch03-pixels.json), [depth capture](batch03-sharp-depth.png),
[frame 100](batch03-sph-frame100.png).
Disposable outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/ff2fac58bb9b/`.

Latest recorded outcomes are **165 passed, 8 failed, none blocked**. The full
profile remains deferred as requested. Next: initial import-only spectral
stretch, followed by the remaining original failures in small batches.

## Batch 4 — first-cube spectral stretch

`volumes.commit` reset spectral stretch for a single-cube replacement only when
there was already one volume. A first manual load has no old volumes, so its
stretch remained at the previous/default value. This was a viewer bug rather
than an outdated test expectation.

The reset now also includes the first single-cube `reload` commit. The existing
grid ratio remains `X size / channel count`. The synthetic 9 × 7 × 5 cube should
therefore start at 9/5. Additions, structural operations and Quick preview keep
their existing preservation paths. The existing rollback and texture-rebuild
restoration still run within the same transaction.

`check_multivolume.py` now starts from stretch 4.5 and verifies that the first
export-and-import load changes it to 9/5. The previously failing refinements
entry independently checks first import from existing images, later single-cube
replacement and preservation across additions, mode switches, export-only work
and cancellation.

Five focused entries passed: `multivolume`, `multivolume_refinements`, `components`,
`loading_shortcuts` and `axes_only_stretch_light`. Their existing assertions also
cover activation rollback, saved state, automatic loading, Quick preview and
axes-only stretch controls. No UI wording, storage or scientific-array behaviour
was changed.

The first sandboxed attempt could not create the export workers' Windows
multiprocessing pipes (`WinError 5`). It did not reach the stretch assertions.
The same focused selection was then run outside the sandbox with the required
approval and passed all five entries. Evidence: [passing runner result](batch04-results.json),
[sandbox attempt](batch04-sandbox-results.json),
[multi-volume checks](batch04-multivolume-1.json),
[refinements](batch04-multivolume_refinements-1.json),
[components](batch04-components-1.json),
[loading shortcuts](batch04-loading_shortcuts-1.json),
[axes-only stretch](batch04-axes_only_stretch_light-1.json).
Disposable outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/4bbf7c3c5712/`.

Latest recorded outcomes are **166 passed, 7 failed, none blocked**. The complete
profile remains deferred until the initial failures are resolved. Next: the
older warning-capture test, followed by the remaining original failures.

## Batch 5 — quiet WCS repairs and warning capture

The original Stage 10b test used `warnings.catch_warnings(record=True)`, bypassing
the diagnostic handler. Stage 27 deliberately retains routine FITS repairs for
the warning box/log while suppressing console output. The test now exercises
the real handler through captured stderr and verifies retained diagnostics,
unrelated warning output and the actual Verbose control.

This exposed a second, genuine failure: `coordinates.Source` captured WCS
warnings internally and then included routine repairs in the model's axes
notices. `analysis.redraw` printed those notices, bypassing quiet mode. A focused
reproduction passed the revised console assertions but failed the existing
`repairs_not_reprinted_as_axes_notices` assertion.

`coordinates.Source` now relays captured routine repairs through the restored
warning handler, using the existing diagnostic policy. They remain available to
the warning box/log and print for new occurrences in Verbose mode. They are not
also published as axes notices. Other model notices retain their existing path.
No coordinate calculation or FITS header modification was introduced.

Both focused runner entries passed: **44 Stage 10b checks and 68 numerical
coordinate checks**. Coverage includes quiet/verbose/unrelated warnings, axes
layout, map motion, operation gating, M33/NGC sky and spectral conversions,
inverse coordinates, rotated/wrapped/coupled WCS, missing rest frequency and
pixel fallbacks. The test explicitly requires the real diagnostic warning hook,
so a missing console handler cannot silently produce a pass.

Evidence: [reproduction result](batch05-reproduction-results.json),
[reproduction log](batch05-reproduction.log),
[passing runner result](batch05-results.json),
[Stage 10b checks](batch05-stage10b.json),
[numerical coordinate checks](batch05-analysis_science.json).
Disposable outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/8e1fefe227da/`.

Latest recorded outcomes are **167 passed, 6 failed, none blocked**. The full
profile remains deferred as requested. Next: the asynchronous query-history
fixture, then the remaining original failures.

## Batch 6 — asynchronous browser query history

The old history fixture mocked browser opening and worker submission but left
SIMBAD server selection live. It started another browser query without completing
the first background server check, triggering the correct pending-query guard.
The [accepted mirror behaviour](../../phase5-developer-tools/stage27/SIMBAD_MIRRORS.md)
performs server selection on a background thread and browser opening/index updates
through Blender's completion poll.

Only `check_stage10c_history.py` changed. All three browser cases now mock the
server-selection boundary and wait for the real completion poll, with a
three-second deadline and timer cleanup. The background thread and application
completion logic remain in use. Basic and combined browser/object queries verify
one server-selection call and one browser opening. The basic case confirms that
completion preserves the submitted histories exactly. The combined case retains
its one-record assertion, and the completed cursor query still must not create
region history. No application code was changed.

Three focused entries passed: **148 history assertions**, plus the existing
`query_links` and `query_import` checks. History coverage also includes real map
generation, parameter snapshots, cancelled/failed submissions, cached evaluation,
safe filenames, atomic-write failures and concurrent appends. No live availability
probe or real browser opening was required.

Evidence: [runner result](batch06-results.json),
[history assertions](batch06-stage10c_history.json),
[link checks](batch06-query_links.json),
[import checks](batch06-query_import.json).
Disposable outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/88a51b7aee5d/`.

Latest recorded outcomes are **168 passed, 5 failed, none blocked**. The full
profile remains deferred as requested. Next: the region-figure slice fixture,
then the remaining animation preparation/copy failures.

## Batch 7 — region-figure slice and survey fixtures

The region-figure test supplied a dataset token and placeholder slice object
without an image manifest. Current renzogram filtering needs the original channel
indices, so the otherwise useful visibility scenario could not finish.

Only `check_stage13_region_figures.py` changed. It now creates one actual central
M33 XY preview slice through the maintained loading path, explicitly orienting
the viewport to select the intended projection. The manifest must reference one
existing image at the expected original channel. The normal last-volume removal
path tears down the preview. Map and annotation object identities are compared
before/after, rather than assuming a fixed count of component fixtures.

Log inspection also caught a callback error in the survey placeholder, which had
no material for the newer opacity updater. It now has a packed 2 × 2 test image
and a material built/applied through the survey helpers. The restored survey
update is called directly so a fixture error propagates to the check instead of
appearing only in a Blender callback log. No application code changed.

The completed figure entry passed **36 assertions**, including actual slice
filtering, management-hide precedence, preview cleanup, numerical annotation
renders, save/reopen and registration. The final log contains no traceback/error
matches. Both renders were visually inspected: hiding Region 1 removes its label
while preserving Region 2. Related wire-visibility and combined-renzogram entries
also passed in the preceding focused run. That earlier run's figure entry was
superseded by the completed fixture and final passing run.

Evidence: [final runner result](batch07-results.json),
[36 figure assertions](batch07-stage13_region_figures.json),
[clean final log](batch07-figure.log),
[related run](batch07-related-results.json),
[wire visibility](batch07-region_wire_visibility.json),
[renzograms](batch07-stage29_renzograms.json),
[before render](batch07-render-before.png), [after render](batch07-render-after.png).
Disposable final outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/b6213cea8ef0/`.

Latest recorded outcomes are **169 passed, 4 failed, none blocked**. The complete
profile remains deferred as requested. The remaining entries are animation
preparation (`particle_template`, `stage16_display_files`, `stage16_fits_template`)
and copied animation assets (`stage16_cancellation`). Next: the unexpected
image-location choice during noninteractive animation preparation.

## Batch 8 — unattended animation image reuse

Animation preparation uses a normal graphics-capable Blender window, so
`bpy.app.background` is false. Its automatic FITS load therefore opened the
interactive foreign-image location dialog when another test project already
owned compatible images. The preparation loop waited for a choice that an
unattended worker could not supply. This caused three initial failures and the
unresponsive windows observed during the full run.

`display_animation_worker.prepare` now explicitly passes `reuse_location='KEEP'`
to the automatic load. Existing immutable image sets are borrowed at their
current locations. This follows the accepted shared-storage contract and avoids
choosing a relocation operation for the user. The policy is local to the
unattended worker; the ordinary interactive loading path was not changed.

The particle-template regression now records PNG paths and SHA-256 hashes after
the first FITS-only setup. Its later FITS/SPH setup must reuse exactly those
paths, with every original file present and unchanged. The initial fixture also
must reside in its original project, establishing genuine cross-project reuse.

All three previously failing entries passed: **23 particle-template, 27 FITS-template
and 45 display-file checks**. The logarithmic-interpolation prerequisite also
passed, giving four successful runner entries. Real standalone workers rendered
particle-only, native-particle, mixed FITS/SPH and FITS-only cases. Original
source/package protections and nonlinear display-file checks passed. No
image-location prompt message appeared in this run's animation-worker logs.
The mixed and FITS-only outputs were visually inspected.

Evidence: [runner result](batch08-results.json),
[particle template](batch08-particle_template.json),
[FITS template](batch08-stage16_fits_template.json),
[display files](batch08-stage16_display_files.json),
[logarithmic interpolation](batch08-stage16_log_interpolation.json),
[mixed output](batch08-mixed.png), [FITS output](batch08-fits.jpg).
Disposable outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/2d7ab6d4158b/`.

Latest recorded outcomes are **172 passed, 1 failed, none blocked**. The full
profile remains deferred until the initial failures are resolved. Next and last
initial failure: copied animation PNG references in `stage16_cancellation`.

## Batch 9 — copied animation recipes and shared cube images

Save As/Copy deliberately leaves immutable cube images shared at their original
locations, while copying other project products. Animation JSON was copied
verbatim, so its `@project/Assets/Cubes/...` paths incorrectly resolved inside the
new project. Preflight then rejected the absent PNGs before the prepared viewer
could resolve its shared image references. This was an application storage bug.

`project_assets.copy_animation_file` now resolves recognized animation recipes
against the original package root, remaps copied product paths, and writes paths
relative to the new project where appropriate. Shared cube paths remain absolute
references to the existing files. Dictionary keys are transformed too, preserving
source-identity lookups. Other animation files retain the ordinary protected-copy
behaviour. Source recipes are untouched, and differing destination recipes are
refused. The comparison accepts Windows text line endings so repeated copies of
the generated recipe remain possible.

The native review now checks shared PNG paths and SHA-256 hashes, unchanged source
recipe bytes, repeated Save Copy, preservation of a deliberately changed
destination recipe and restoration of the current package selection. The final
cancellation entry retains its original zero-export assertions for copied/moved
packages, with wording updated for the accepted shared-image contract.

The final focused animation run passed **17 base, 69 native/review, 11 extended
and 8 cancellation assertions**. Both copied and moved packages rendered without
FITS re-export. Their frames were visually inspected. Cancellation interrupted
active FITS export and isosurface generation, removed transient data, preserved
project cube assets, and cleaned an abandoned job. The separate project-storage
entry also passed **106 assertions**, covering the existing ownership/save
contracts. The inventory audit and scoped whitespace checks passed.

Evidence: [animation runner result](batch09-results.json),
[base assertions](batch09-stage16_animation.json),
[extended and native assertions](batch09-stage16_extended.json),
[cancellation assertions](batch09-stage16_cancellation.json),
[storage runner result](batch09-storage-results.json),
[storage assertions](batch09-phase3_projects.json),
[copied frame](batch09-copied.png), [moved frame](batch09-moved.png).
Disposable animation outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/ca3c0045bf79/`.
Storage evidence is from `Runs/a4112cf800f4/`. That earlier run stopped at a new
repeated-copy assertion because the initial comparison used LF bytes against the
Windows writer's CRLF output. Its animation result is superseded by the final run.

Latest recorded outcomes are **173 passed, none failed or blocked** across the
full run and focused follow-ups. This is not a fresh full-profile pass. All
initial failures now have passing focused results. Rhys explicitly deferred the
next complete run until **13 November**. No full suite was repeated in this batch.
