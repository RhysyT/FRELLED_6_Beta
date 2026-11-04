# Phase 5 Stage 26 — Safety limits, 4 November 2026

Stage 26 behaviour accepted by Rhys. Final UI refinements are checked below.
This is the authorised Stage 26 scope only.

## Controls and behaviour

"FITS Developer" contains "Safety limits", with the normal body help button and
three shared columns: labels, "Apply" checkboxes and numerical sliders. All six
limits default enabled. Unchecking a limit disables its slider and ignores that
limit. Values and toggles are saved with the scene. Rhys supplied the safety help
and shortened the heightfield help.
The narrow factory sidebar elides some long labels, as shown in the retained
screenshot. The checkboxes, sliders, full numerical values and "Apply" heading
remain aligned. Widening the sidebar reveals the full labels.

| Limit | Default | Soft maximum | When applied |
| --- | ---: | ---: | --- |
| Heightfield vertices | 1,000,000 | 10,000,000 | Reduce mesh sampling while retaining the slice aspect ratio |
| Contour/surface vertices | 1,000,000 | 10,000,000 | Reject a region map whose total across its levels/components exceeds the limit |
| Segmentation objects | 1,000 | 10,000 | Offer "One object" or "Separate objects" above the limit |
| Survey pixels per side | 4,096 | 8,192 | Coarsen the requested survey grid so neither side exceeds the limit |
| Query marker objects | 1,000 | 10,000 | Offer "One object" or "Separate objects" above the limit |
| Particles/vectors per file | 50,000,000 | 1,000,000,000 | Offer "Proceed anyway" or "Cancel" above the limit |

The heightfield properties retain their existing saved names and live updates,
but their controls have moved out of "Heightfield display". Renzogram budgets
count contour vertices, excluding the four corners of the supporting plane.
Existing voxel/segmentation mesh budget callers also use the scene vertex limit.
Failed mesh generation retains previous maps.

Segmentation counts all proposed masks across the selected regions. A combined
mesh retains each mask's material and ID, with live colour/opacity controls.
Queries count proposed markers across the selected regions, including existing
marker objects in those regions. Basic and advanced queries both offer the same
choice. Their previous hidden 1,000-row/marker cutoffs no longer prevent that
choice. Combined imports create **one object per region/batch**, retaining the
existing region ownership contract. A combined query mesh includes its labels,
with independent marker/label visibility, size, label position, colour,
projection/stretch updates and offline suppression. Individual items in a
combined mesh are not separate selectable Blender objects. Segmentation colours
remain separate materials, which display separately in material shading.

Survey requests explicitly carry the selected pixel limit into the external
worker. The old fixed 256 MiB image ceiling is removed from validation. Download
byte allowances accommodate the requested dimensions and FITS float64 pixels,
with no image byte cap when the pixel limit is disabled. Metadata/download time
limits and returned-image dimension/WCS validation remain independent.

Particle/vector readers count FITS table rows from headers and scan text row
counts before allocating full numeric columns. Image particles count finite
voxels after reading the FITS cube, before allocating their point table. The
limit is per input file, including a single file containing multiple frames.
Component vectors share particle rows rather than being counted twice. Regional
vector imports use the same limit. Sequence playback checks later files too.
Overrides apply to the specific path, byte size and modification time, rather
than switching off the scene limit. Opening another project clears pending
dialogs. Background scripts reject excess counts unless explicitly overridden.

## Implementation

`viewer/safety_limits.py` owns scene settings, the panel and undoable confirmation
callbacks. `safety_policy.py` supplies Blender-independent file checks used by the
particle worker and vector readers. `query_combined.py` builds one marker/label
mesh without first creating a large population of persistent Blender objects.
Existing mapping, survey, segmentation, query and particle entry points retain
their normal transaction/worker paths.

The existing empty viewer and launchers are unchanged. External Python remains
authoritative. No scientific dependencies, user preferences or supplied data were
changed. Rhys's existing Roadmap changes are outside this implementation commit.

## Final UI refinements

The final heading is "Safety first ! Set limits for memory usage". It uses the
same heading/help-button helper as the other panels, restoring the standard icon
size. Rhys confirmed that the standard sidebar width is the target, so no special
adaptation for the narrow factory sidebar is required. The Apply column remains
closer to the sliders. All twelve controls have description-only tooltips, with
Rhys's exact revised wording. Limits, defaults and import behaviour are unchanged.

Rhys's safety help and shortened heightfield help are included unchanged. The
obsolete placeholder assertion now checks that both pages load through the same
reader used by the help window. The [bounded check](help-checks-run.json) passed
all [53 assertions](help-checks.json), and the [standard-heading GUI run](heading-gui.json)
passed all eight existing assertions. The complete scientific suite was not rerun.

The [earlier refinement GUI run](refinements-gui.json) and screenshots of its
[panel](refined-developer-defaults.png), [Apply tooltip](refined-apply-tooltip.png)
and [heightfield tooltip](refined-limit-tooltip.png) preserve the preceding wrapped
heading and establish the tooltip display. The final version uses the shared
single-row heading helper instead.

## Validation

All fixtures were small. No synthetic source approached the delivery limits and
no 8k image cube was created or loaded. Existing checks additionally use the
supplied M33 data. These checks establish bounded behaviour, not performance or
memory capacity at the maximum settings.

- [53 new bounded assertions](checks.json): defaults/soft maxima, enabled and
  disabled limits, summed contour levels, survey grids/WCS, segmentation
  grouping/materials/rollback, both query workflows, aggregate query counts,
  combined visibility/appearance, text/FITS/image particles, vectors, later
  sequence files, worker refusal before array output, save/reopen and registration.
- [Initial focused regression run](regressions-initial.json): 11 entries passed:
  Stage 26, survey science, flux contours, isosurfaces, query import, renzograms,
  segmentation, Stage 22 vectors, Stage 25 cleanup, catalogue Blender and
  catalogue refinements.
- [Final focused run](regressions-final.json): six affected entries passed again
  after aggregate-count, renzogram-budget and callback-lifecycle refinements.
- [Final isolated GUI run](regressions-gui.json), with [eight assertions](gui-checks.json):
  real particle-worker Cancel/Proceed with three rows and a limit of two,
  combined-object confirmation, the actual two-mask segmentation dialog with a
  limit of one, error-free dialog drawing and restored delivery defaults.
  Screenshots were inspected: [panel](developer-defaults.png),
  [particle warning](particle-confirmation.png), [object choice](object-choice.png)
  and [segmentation choice](segmentation-choice.png).

Early fixture failures involved an invalid region name, a project directory not
yet created and selecting the wrong region for a cached query. Those setup errors
were corrected. The first GUI inspection exposed missing warning text because a
worker timer has no UI region. Dialog wrapping now works without one. An
unnecessary native resize probe failed and was removed. Its report originally
used an unrecognised `failure` key, so that intermediate runner result was a false
positive. The fixture now writes `success: false` and `error` on failure, and the
final run above completed all eight assertions. Early cramped column layouts
were also replaced by a single "Apply" column heading, keeping numeric values
readable. The initial assertions alone were not treated as visual acceptance.

The full regression suite and live network services were not rerun. The maintained
manifest/inventory now include both Stage 26 checks (141 entries, 135 distinct
maintained scripts, 403 total tools). Next: Rhys's next bounded assignment.
No GitHub push is authorised for Stage 26.
