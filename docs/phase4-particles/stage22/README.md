# Stage 22 — region vectors

26 October 2026. Implements the accepted [Stage 19 contract](../stage19-vectors/README.md#stage-22-contract-and-reusable-work)
using the [GPU vector prototype](../vectors/README.md). The existing Region mapping
GUI now loads static vector maps. No template, launcher or later stage changes.

Rhys's practical review accepted the basics. The subsequent
[refinements](refinements/README.md) remove grey native anchor points, compact the
size controls and add animated vectors alongside particle components. The checks
and screenshots below retain the initial Stage 22 implementation evidence.

## Behaviour

Choose "Vectors" in "Region mapping", select a region, choose its source, and press
"Generate". Each selected region uses its own source and appearance settings.
The active selected region supplies the settings shown in the panel. Generation
replaces each selected region's single vector map. All selected regions are staged
before replacing any existing maps, so a failed source/region preserves them.

The first six table columns are **x, y, z, dx, dy, dz**, in shared FITS pixel
coordinates, with the same zero origin as particles/FITS. Further columns are
ignored. TXT/DAT/ASC and whitespace/tab-separated tables and CSV are supported.
Commented headers starting with `#`, `!`, `//` or `;` are ignored. Inline `#`
comments are allowed. Uncommented headings, short/nonnumeric rows, non-finite
numbers and coordinates outside float32 range reject the whole generation.
FITS/FIT/FTS sources use the **first ASCII or binary table HDU** and its first six
scalar numeric columns. Integer FITS nulls are rejected. Image-only FITS sources
are rejected. Regional vectors have no column/HDU selector or sequence playback.

Only rows whose **anchors are inside the region, including its boundary**, are
retained. A vector starting outside is excluded even if its shaft crosses the
region. Included arrows can extend beyond the boundary and are not clipped there.
Filtering reuses the Analysis mask membership rules: analytic transformed
primitives and closed, consistently oriented edited meshes. Regenerate after
changing region geometry, the source path or file contents. An empty selection
of rows produces an empty map with a reported count of zero.

Pixels and displacement components both map to Blender `(x, z*stretch, y)`.
The "Line length" multiplier acts on displacement. Spectral stretch updates
anchors and displacements immediately, including collapse to zero and restoration.
Length zero and zero displacement have no GPU shaft/head. Thickness multiplies
the prototype's 1.5-pixel line width. Head size independently scales both head
dimensions about the unchanged tip. Zero hides the heads. At unity, each head
extends back 25% of the displayed vector length, with half-width 12%. Shaft and
head colours update immediately and belong to the region.

## Ownership and lifecycle

`viewer/vector_io.py` parses tables. `vector_render.py` adapts the prototype's
instanced GPU lines, adding separate colours and head sizing. It creates resources
only in a real draw context, restores GPU depth/blend/width state, and retains the
prototype's depth testing without depth writes. Heads lie in one plane and can
appear edge-on. Mutual occlusion between crossing vectors remains limited.

`vector_runtime.py` stores only the filtered snapshot in a loose-vertex mesh with
canonical anchor/direction attributes. The map object carries normal product and
owner tags, bridging the GPU display to "Select", "Delete", visibility and region
figure controls. The refinement's empty evaluated geometry suppresses native anchor marks.
It is selectable through "Select" and the Outliner. Native region selection
outlines remain enabled. Source changes do not alter a generated snapshot until
regeneration.

Snapshots, appearance and hidden state survive project saves and undo/redo.
Reopen reconstructs GPU resources without rereading the external source. Deleting
a region through FRELLED or Blender removes its orphaned map and releases GPU
resources. Unregister/load/undo/redo clear runtime resources. Region history records
each owner's source, actual appearance, filtered count, geometry and boundary rule
in its normal `Regions/<region>_maps.json` file. Histories use the existing project
folder flow. External source ownership/rebasing, figure export and prepared display
animation integration remain future work, as specified in the Stage 19 handoff.
Full vector help remains a placeholder for Rhys.

## Validation

- **38 background checks passed**, via [check_stage22_vectors.py](../../../tools/check_stage22_vectors.py):
  text/binary/ASCII FITS readers, null/non-finite/bad rows, boundary/crossing rules,
  sphere and rotated region membership, signed directions, spectral stretch through
  zero, independent owners/history, replacement rollback, source-free reopen,
  selection/visibility, deletion and registration cleanup.
  [Checks](checks.json), [log](background.log), [run](focused-run.json).
- **19 live viewport checks passed**, via [review_stage22_vectors.py](../../../tools/review_stage22_vectors.py).
  Actual framebuffer readback distinguishes shaft/head colours, removes green
  pixels for headless mode, measures doubled shaft width, halved length and doubled
  head extent. Undo/redo, orbit/stretch, trusted project startup, GPU reconstruction
  on reopen and native region deletion were exercised.
  [Checks and pixel counts](gui-checks.json), [log](viewport.log), [final run](gui-run.json).
  [Heads](vectors-heads.png), [headless](vectors-headless.png),
  [larger heads](vectors-large-heads.png), [oblique/stretch](vectors-oblique-stretched.png)
  and [reopened](vectors-reopened.png) were visually inspected. Controls are visible
  without dialogs obscuring the final captures.
- **21 maintained Stage 19 checks passed** ([results](stage19-checks.json)).
  Its obsolete placeholder assertions now verify missing-source rejection and
  harmless Select/Delete with no existing maps. Source targeting, independent
  settings, saved enum values, persistence and registration checks are retained.
- **Six nearby regression entries passed**, including their sequence prerequisite:
  `particle_sequence`, `stage20_nbody`, `stage21_sph`, `stage13_region_figures`,
  `regions`, `stage10c_history`. [Run](nearby-run.json). That aggregate also retains
  the first vector viewport failure, subsequently resolved by the final run.
- The inventory audit passes with **293 baseline/377 current tools and 120 entries**.
  Both new tools are maintained manifest entries. This task did not rerun the full
  120-entry selection. All eight affected viewer modules parse and the task diff
  passes whitespace checks.

The first viewport run timed out after reopen because the test timer did not
persist across file loading ([log](initial-viewport.log)). The corrected run
passed, but screenshot inspection found a scripts-disabled dialog. Switching the
test to trusted startup then exposed stale test screen references after startup
replaced the screen ([failure](harness-failure-run.json), [trace](harness-error.txt)).
The final harness uses a persistent timer and obtains fresh UI references after
loading. These were test-harness corrections, with no unrelated production fix.

The practical demo is retained at
`../User Stuff/Testing/Runs/2b99dbe69d2b/Stage22 vectors/Demo/Vectors.blend`.
Its CSV is alongside the Demo folder. The snapshot draws without the CSV, which
is needed only for regeneration. Configuration was isolated under the run's
`config/` directory, with preference autosaving disabled. Blender 5.2.1/OpenGL,
RTX 2060. No benchmark was rerun. Supplied FITS/vector coexistence, figure exports,
other GPU backends and scientific colour matching are not established.

Stage 22 is ready for Rhys's practical review. No later stage was started.
