# Stage 19 — vector GUI and implementation handoff

25 October 2026. Rhys accepted the [particle GUI](../stage19/README.md) without
refinements and requested this final GUI portion of Stage 19. Rhys accepted
Stage 19 as complete on 25 October 2026. No particle/vector reader or renderer
is integrated yet.

## Implemented interface

In "FITS Analysis" → "Region mapping", "Vectors" is the last item in the group
with "Axes" and "Flux voxel map". It is appended with enum value 12, preserving
the existing saved product values.

Select a region to edit its line colour, arrow colour and three size multipliers:
line length, line thickness and arrowhead size. Rhys explicitly requested separate
length and thickness controls when asked to clarify "line size". Multipliers
default to 1. Arrow size permits zero for the later headless rendering mode.
The file path and browser are below the appearance controls.

Each region object has one `frelled_vectors` settings group. There is no component
list and no support for multiple vector maps on a region. Selecting a different
region reveals its independent settings. With several regions selected, only
the active region's settings are edited, explicitly labelled in the panel. If
there is one selected region it can be used even without an active object.
Otherwise ambiguous/no selection disables the settings and browser.

The browser accepts TXT, CSV, DAT, TSV, ASC and FITS/FIT/FTS extensions. The particle
browser now includes the same FITS extensions. These are selection filters only,
not implemented readers. Choosing a file stores its path, bound to the region
that opened the browser even if selection changes while it is open. The settings
survive save/reopen through the normal project save helper. No asset copying or
source rebasing is added at this stage.

"Generate", "Select" and "Delete" are disabled for vectors. Direct calls to their
vector actions also return CANCELLED with an explicit placeholder message, without
creating an output folder or maps. Existing "Sum flux" controls retain their own
behaviour. Vector tooltips and the new help subsection are placeholders.

Implementation: [region_vectors.py](../../../FRELLED%206/viewer/region_vectors.py),
[mapping.py](../../../FRELLED%206/viewer/mapping.py) and normal viewer registration.
The scene-level `frelled_mapping.vectors` group only supplies disabled no-selection
defaults. The future backend must use the region object's settings. No scientific
or GPU callbacks run from these properties yet.

## Stage 22 contract and reusable work

- One vector source/map per region. Read x, y, z, dx, dy, dz, ignoring commented
  headers in text tables. Support common text formats and FITS **tables**, rather
  than treating a FITS image cube as six vector columns. Actual parsing, table/HDU
  selection and malformed/non-finite row handling remain subsequent work.
- Load only vectors visible within that region. Regeneration may be required
  after changing the region size. Do not load an unrestricted full-file display
  and merely imply that it has been region-filtered. The boundary rule for arrows
  crossing the region edge (anchor inclusion versus intersection/clipping) remains
  a rendering-stage detail, not something this GUI settles.
- The two colours and three multipliers affect every vector of that region.
  Length scales the displacement from dx, dy, dz. Thickness and head size are
  independent. Repeated generation should replace that region's one vector map.
- Use the accepted GPU approach. The [vector report](../vectors/README.md) and
  `GPUVectors` in [phase4_vector_demo.py](../../../tools/phase4_vector_demo.py) are
  the reusable prototype. It already supports length, width and optional heads.
  Separate shaft/head colours and independently scaled heads still need renderer
  work. Do not copy its demo registration and synthetic loader into production.
- Integrate region ownership, visibility, removal, selection, save/reopen and
  cleanup. The current map visibility discovery expects owner/product tags on
  Blender objects, so a GPU-only backend needs a deliberate bridge to that system.
  Region history should record the settings of each region, not the unused
  scene-level vector defaults. Source ownership/rebasing and figure export remain
  future lifecycle work.

## Particle coordinates and spectral stretch — accepted addition

Rhys requires "Spectral stretch" to apply to particles. When only particles are
loaded, the default factor must be 1, so one input pixel corresponds to one Blender
unit in FRELLED's coordinate convention. When particles and FITS data coexist,
assume that their pixel coordinate systems are identical. Astrophysical world
coordinate input is not required.

This is recorded for subsequent stages only. No stretch callback, import default
or renderer changed here. Reuse the existing FITS-to-Blender convention in
[spectral.py](../../../FRELLED%206/viewer/spectral.py): `world()` permutes FITS
`(x, y, z)` to Blender `(x, z, y)`, with spectral stretch on Blender Y. A unity
scale does not discard that shared axis convention. Keep the same pixel origin
as the FITS display. The [particle reader contract](../stage19/README.md#reader-contract-for-subsequent-stages)
still defines component columns and animation.

## Validation and next action

- [21 focused Blender checks](checks.json), via
  [check_stage19_vectors.py](../../../tools/check_stage19_vectors.py): stable enum
  values, region targeting, independent defaults, browser target retention,
  placeholder actions without output creation, existing product settings,
  save/reopen, separate colours, FITS filters, registration lifecycle and region
  removal. [Log](check.log).
- [Six native GUI groups](gui-checks.json), via
  [review_stage19_vectors.py](../../../tools/review_stage19_vectors.py):
  [no selected region](no-region.png), [vectors](vectors.png),
  [multiple selection](active-region.png), [file browser](source-browser.png),
  [Axes](axes-regression.png), [Flux voxel map](voxels-regression.png).
  All screenshots visually inspected. No Python draw errors in the [GUI log](gui-review.log).
- Blender 5.2.1, isolated `%TEMP%/FRELLED-stage19-vectors/config`, autosave disabled.
  Only synthetic region geometry was used. Other Analysis panels were hidden in
  the review process to expose Region mapping without scrolling. That test-only
  state was not saved. No rendering, file parsing, FITS integration, performance
  tests, mouse gestures or narrow-window checks were claimed.

Stage 19 is accepted complete. Next: Stage 20 (N-body implementation), in a new
conversation initiated by Rhys. No later stage is started here.
