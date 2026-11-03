# Current handoff — Phase 4 complete, 2026-11-03

## Accepted scope and next action

Rhys accepted **Phase 4 as complete** on 3 November 2026, including the final
particle animation template and his revised help/guides. The completion checkpoint
is `phase-4-complete` on `phase3-project-assets`, with the authorised private
GitHub backup at `origin`. Phase 3 remains tagged `phase-3-complete`; `main`
retains Phase 2. See [local Git](LOCAL_GIT.md). The
[preceding handoff](CURRENT_ARCHIVE_2026-11-03_PHASE4.md) preserves detailed
development status. Next: await Rhys's next bounded task. Phase 5 is not yet
authorised for implementation. Never edit his Roadmap.

The [regression suite](REGRESSION_SUITE.md) schedules 139 entries (133 distinct
scripts, including 82 baseline scripts). Its [inventory](regression-suite/README.md)
accounts for 293 baseline/401 current tools. Use the maintained runner. Focused
checks are recorded per feature. This backup did not rerun the full suite or
Blender/scientific checks. The final example's executable AST is unchanged by
Rhys's wording edits.

## Accepted particles and vectors

`viewer/particles.py` owns components/UI. `particle_io.py`, `particle_runtime.py`
and `particle_render.py` own reading, state and drawing. Sources remain external.
[N-body](phase4-particles/stage20/README.md) and
[SPH](phase4-particles/stage21/README.md) share scalar text/FITS table and FITS
image readers. Single-file animation requires constant counts; Sequence permits
changing counts. Gaps hold the preceding file, and endpoints hold outside the
range. Coordinates map `(x,z*stretch,y)`, with stretch 1 without FITS. Radii remain
round. SPH uses outer support radii and additive visual halos, not physical density
reconstruction.

[Stage 24](phase4-particles/stage24/README.md) includes GADGET FITS conversion,
median/camera tracking, adaptive clipping, independent logarithmic opacity/colour,
image particles, size-column defaults and saved display ranges. Recognised
smoothing-length column names take precedence, otherwise exactly four columns
select column 4 for size. Counts are unrestricted; GPU draws split at texture
limits. Development Blender has h5py 3.16.0; release dependency bundling remains
future work. Rhys revised the [HDF5 guide](../FRELLED%206/docs/guides/HDF5_PARTICLE_CONVERSION.md),
whose earlier executable checks covered GADGET and SWIFT.

[Vectors](phase4-particles/stage22/README.md) read x,y,z,dx,dy,dz in columns 1–6.
Regional maps retain snapshots filtered by anchors inside/on the region and need
regeneration after edits. Component vectors share particle frames/visibility,
with independent appearance. Invalid vector columns leave valid particles visible.
Regional vector source ownership/rebasing, prepared-animation integration and
figure export remain limitations from that report. Arrowheads can be edge-on
and crossing lines lack mutual depth writes.

[Stage 25](phase4-particles/stage25/README.md) supplies cancellable worker reads,
disabled busy controls, status, path hints and Fly/Walk clipping protection.
[Performance refinements](phase4-particles/stage25/performance/README.md) avoid
stationary-camera transform tags and reuse held/static buffers. Rhys identified
large overlapping particles as the major GUI slowdown. No further GUI fix is
pending. The saved, scene-wide [High precision toggle](phase4-particles/stage25/high-precision/README.md)
defaults off and accumulates GPU particles in RGBA16F without repacking data.

[Millennium tests](phase4-particles/stage25/millennium/README.md) record Rhys's
observation that roughly 40 million simulation particles load in a few seconds
and remain usable with reduced FPS. This is not a universal benchmark or memory
guarantee. His translated 20/40-million-row FITS tables were verified value by
value. Appearance errors retain valid source data: choosing Custom size recovers
without rereading. Loading-speed optimisation is deferred.
[Get data levels](phase4-particles/stage25/data-levels/README.md) uses current-frame
raw particle values: opacity column, then colour, then column 4. Results populate
Export data range without changing display cuts. With a loaded FITS volume,
hiding all components restores the FITS levels path. Rhys accepted this feature.

## Animation, help and validation

[Particle animation](phase4-particles/stage25/animation/README.md) animates opacity,
Custom RGB and size through GUI endpoints/display files. Other choices use the
end display. Particle time is independent of FITS slice time. Both animation
render buttons include GPU/SPH capture. The [example template](phase4-particles/stage25/template/README.md)
can prepare one FITS volume, one particle component or both without a user-created
viewer. `PARTICLE_FILE=None` disables particles by default. `PARTICLE_SETTINGS`
supplies fixed reader/display choices and ranges. Particle-only startup fits a
wireframe region/camera. Per-frame particle examples remain None by default.
Twenty standalone assertions and the existing particle-animation check passed,
including inspected GPU, Native and FITS/SPH images. Earlier corrected failures
remain in the report. Rhys accepted the extension and made final wording edits.

Rhys authored/revised Particle display and regional vector help, accepted the
remaining wording, and revised the animation/HDF5 guides. These are included in
the completion commit. Unfinished features keep PLACEHOLDER help. The maintained
empty viewer blend and launchers are unchanged. GPU particles still lack reliable
FITS/native-scene occlusion, including the separate capture depth pass. Cache UI,
other GPUs and long playback remain unverified/unimplemented as recorded. These
do not reopen the accepted Phase 4 scope.

## Storage and earlier accepted features

Projects own immutable `Assets/`. The disposable index owns no images. Use
`viewer/work_paths.py` for temporary outputs and `viewer.saving.save_project`
for scripted saves. Save As copies assets, preserving the original. External
Blender, FITS/particle inputs and user-added resources are not bundled. Never
clean project assets as cache. Close workers before clearing disposable outputs.
Animation capture requires Windows/graphics. Edits need preparation again;
opening a prepared scene never renders.

Earlier [Phase 3 checks](phase3-final/README.md), [axes](stage17-refinements/README.md),
[figures](../FRELLED%206/docs/FIGURES_STAGE14.md), [analysis](../FRELLED%206/docs/SUM_FLUX.md)
and project ownership remain accepted. Region clip defaults off, needs one active
selected region and yields to camera clipping. Split views cannot clip independently.
Coordinates/Navigation use the right TOOLS region (N); other panels use the left
UI region (T). Navigation Auto starts off and slice locking takes precedence.
Preserve selection outlines. Analysis remains synchronous after busy controls
paint. Existing mask, WCS/beam, position-fit uncertainty and region-format limits
remain documented. Consult the [evidence index](EVIDENCE_INDEX.md) for the relevant
report only.
