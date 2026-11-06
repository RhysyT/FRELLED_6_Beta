# Stage 29 — first three deferred UX issues

Implemented and checked on 6 November 2026. Ready for Rhys's review. This covers
only the three assigned issues. Stage 29 as a whole remains in progress.
Rhys subsequently confirmed particle directory memory and reordering. The 2D
preview's image generation/display is confirmed. Its 3D mode transition was then
refined as recorded below and is ready for review.

## Particle source directory

The particle file chooser starts in the directory last selected through that
chooser, shared by the particle components in this scene. Before a directory has
been selected it falls back to the current component's source path. The hidden
`frelled_particles.source_directory` setting belongs to the scene, so different
Blender instances do not share a global directory. Saving a viewer also saves its
directory, which was straightforward and is within the permitted persistence
scope. Cancelling the chooser leaves the remembered directory unchanged.

`viewer/particles.py` records the absolute parent directory when a source is
chosen. It also clears a reused operator's stale target when there is no active
component. Source loading and its existing asynchronous behaviour are retained.

## Quick preview in 2D

2D Quick preview requests only the central original slice of the projection
facing the current viewport. It samples the active 3D viewport, or the largest
viewport for that scene when called from elsewhere, using the normal projection
selection policy. Without a viewport it falls back to the remembered projection.
For even lengths it chooses the lower of the two central original slices.
Sparse sampling does not displace this choice. 3D preview keeps its preceding
shortest-projection behaviour.

`jobs.py` supplies explicit original indices. `sampling.requested_indices` is
shared by the exporter, cache validation and resolution. Compatible complete
exports can supply the one requested image without exporting again. A preview
bundle cannot satisfy an ordinary full-projection request. The preceding exact
exporter hash remains accepted because the scalar encoding has not changed.
Published bundles retain their explicit slice request for recovery.

`loading_shortcuts.apply_preview` selects the projection and remembers image
frame 1. The existing 2D commit/synchronisation sets the playback range and current
frame to 1. The geometry still uses the original central slice coordinate and the
UI reports, for example, `XZ slice 8 (image 1 / 1)`. Display appearance settings
are retained. The existing common-grid rules for multiple FITS files remain:
other loaded files need matching cached slices. The shortcut does not launch
additional exports for companions.

The orientation sequence uncovered an existing axes failure. A retained XZ axes
layout could access missing XZ coverage after another projection was loaded. The
small guard in `axes.update` uses the cube centre for choosing the axes boundary
when XZ images are absent. It preserves the retained layout. The initial failure
is retained in [its log](missing-XZ-initial-failure.log).

## Reordering paired components

In 3D Multi component mode, `volumes.structural` now writes the new list and active
row directly. Opacity/colour roles and selection remain keyed by their original
file IDs. It neither validates/reopens FITS sources nor schedules construction.
Existing objects, meshes, images, materials, node groups and collections survive.

A cached 2D view still needs its coincident overlays in the new list order. Its
small material-slot/face assignment is updated in place, preserving its
resources too. Reorders while actually in 2D, independent 3D volumes, removals,
and component-mode changes retain their preceding staged construction paths.

## Checks and evidence

- [39 Blender checks](blender-checks.json), including real single-image export
  workers for XY/XZ/ZY, pixel-for-pixel comparisons with the expected source
  planes, original coordinates, sparse-independent centres, timeline/appearance,
  full-cache reuse, pre-change exporter compatibility, failure rollback,
  save/reopen, repeat registration and cached 2D overlay ordering.
  [Final runner result](blender-run.json).
- [Four native GUI checks](gui-checks.json) and
  [runner result](gui-run.json). The actual picker opens a new component in the
  remembered directory and cancellation preserves it. A real 2D Quick preview
  displays the central XZ plane even though XY is shorter. Inspected screenshots:
  [particle picker](particle-picker.png), [central preview](central-preview.png).
- Existing `components`, `loading_shortcuts`, `particle_appearance`,
  `multivolume` and `multivolume_cache` regressions passed in the
  [initial run](initial-regression-run.json). Its new Stage 29 fixture failed
  first because it had not initialised both display ranges. Corrected before
  the final run. Later orientation checks exposed the axes bug above.
- [17 shared-storage checks](storage-checks.json) passed, as did the two
  [axes regressions](axes-regression-run.json): `axes_only_stretch_light` and
  `region_axes`. The new scripts are wired into the maintained suite and its
  inventory audit passed. Scoped Git whitespace checks passed.

The first GUI capture was obscured by Blender's disabled-script prompt because
the review opened the trusted template with scripts disabled. The final run uses
the normal trusted-template startup and the inspected screenshot is unobscured.
An initial default-output attempt and a sandboxed worker rerun were blocked by
Windows permissions. Successful runs used approved execution and isolated TEMP
folders, settings, image repositories and Blender configuration. No user data,
shared production images or normal preferences were changed.

No full suite, large-file timing benchmark, simultaneous live multi-instance
exercise or complete animation export was run. Reordering's avoidance of work
was checked by unchanged resource pointers and forbidden rebuild/validation
calls, rather than a synthetic large cube. The preview exporter still reads and
scales the input cube before emitting its one image.

## Refinement — leaving a 2D Quick preview

Rhys found that the initial mode switch built a 3D display from the preview's
single-image coverage. The switch now recognises 2D previews, including older
unmarked saved previews, and resolves ordinary complete projection coverage from
the existing image repositories. It requires the same source identity, export
range/log setting and requested sampling. Explicit preview bundles are excluded,
even when a degenerate/sparse grid would otherwise make their one slice appear
complete. No export worker is started.

When compatible coverage exists, the normal staged builder/commit loads those
projections in 3D. Multiple FITS files use their common compatible projections.
The commit changes mode only after construction succeeds. Cancellation/failure
retains the 2D preview. Stable IDs preserve component roles, active selection and
the 3D appearance bank. Mode switching can use valid cached images without the
original FITS source. Returning to 2D maps the original central slice to the
corresponding image frame in the restored coverage.

Without compatible common coverage, the switch enters 3D with axes alone. The
preview is retained for a return to 2D. The visibility gate also hides any stale
3D single-slice collection from an earlier viewer. A normal subsequent load or
3D Quick preview clears the preview marker. The change is in
`loading_shortcuts.py`, `modes.py`, `volumes.py` and `geometry.py`.

- [55 focused Blender checks](transition-blender-checks.json) and
  [runner result](transition-blender-run.json), including the original checks
  plus axes-only transitions, older-preview recognition, full/partial cache
  restoration, rejection of a different export range, no new image publication,
  missing FITS source, cancellation and injected activation failure, central-frame
  restoration and paired-component roles/appearance.
- [Six native GUI checks](transition-gui-checks.json) and
  [runner result](transition-gui-run.json). Inspected screenshots show
  [axes alone](preview-3d-axes-only.png) with no other images, and
  [a restored cached volume](preview-cached-3d.png) with full projections.
- Component and loading-shortcut regressions passed again in the
  [transition regression run](transition-regression-run.json). That run's first
  new assertion incorrectly checked collection viewport disabling rather than
  the viewer's per-object hiding. The assertion was corrected before the final
  focused run. Inventory audit and scoped Git whitespace checks passed again.

The same isolated-TEMP policy and validation limits above apply. No new supplied
data workload, full suite or large-file benchmark was needed for this refinement.
