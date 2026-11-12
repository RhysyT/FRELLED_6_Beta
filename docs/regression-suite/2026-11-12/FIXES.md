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
