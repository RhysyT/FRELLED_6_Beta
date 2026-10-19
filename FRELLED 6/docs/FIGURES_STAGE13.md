# Stage 13 — region/figure management

Implemented 19 October 2026 on the local `phase3-project-assets` branch. Ready
for Rhys's interactive review. Stages 11 and 12 remain accepted. Nothing pushed.

## Behaviour

The **Region/figure management** panel follows **Region annotations** in
**FITS Figures**, with the legacy heading and three buttons:

- **Focus on selected** hides every unselected region and its components. It
  retains the current visibility of selected regions and their components.
- **Hide this one** hides all selected regions and their components. Multiple
  regions are supported despite the singular legacy label and tooltip.
- **Reveal everything** reveals regions and their components and clears their
  individual annotation, map, axes and catalogue hide switches. No selection is
  required. Focus and Hide do nothing when no region is selected, matching FRELLED 5.

Both viewport and render visibility follow these commands, including every view
layer containing the object. Components are found through their region references,
not name matching. Renaming therefore does not break association. Coverage includes
annotations, planar scientific maps, contours, renzograms, isosurfaces, segmentation
maps, survey maps, flux voxel clouds, region axes, colour bars and catalogue markers
and labels. Main data, main axes and unrelated user objects are not hidden by these
commands. Main axes labels retain their existing relationship to visible colour bars.

Rhys explicitly chose to retain automatic slice filtering. Reveal therefore keeps
region bodies outside the current 2D slice hidden. Existing opacity clipping,
catalogue suppression and colour-bar precedence also retain their usual behaviour.
Hidden figure regions stay hidden when individual map controls, appearance updates,
frame updates or native renders reconcile visibility. New annotations inherit the
owning region's figure hide state. Reveal restores all regions' figure visibility
rather than recovering the particular visibility arrangement before Focus.

The original three tooltips from `inventory/exports/FRELLEDFigures.py` are verbatim:

- `Hide all unselected regions and their components`
- `Hide the currently selected region and all its components`
- `Reveal all regions and their components`

The help button routes to a PLACEHOLDER for Rhys to fill in.

## Implementation

`viewer/region_figures.py` owns the operator, panel, component lookup and immediate
visibility refresh. Its classes are registered through `viewer/figures.py`.
`regions.figure_hidden` supplies the persistent owner flag. Existing component
visibility functions combine it with their own hide settings, so timers and
appearance updates cannot undo the command. Annotation visibility retains its
separate local hide state, including migration of existing saved annotations.
Native annotation hiding under selected regions is preserved by Focus.

The affected map and legend modules add the owner gate at their existing visibility
decisions. Renzograms already use the survey visibility helper. Reveal forces a
legend refresh to retain precedence and unused-label hiding even when a cached
visibility signature is unchanged. Axes refresh restores right-hand main labels
when every colour bar is hidden and suppresses them again when bars return.

Settings are blend-owned and undoable. No new external assets or file formats are
introduced. Supplied FITS files, the maintained template and normal user preferences
were not saved or modified.

## Validation

All checks ran in Blender 5.2.1 with an asserted isolated configuration. Disposable
outputs use `viewer.work_paths` under the task-owned working directory.

- `tools/check_stage13_region_figures.py`: **33 assertions passed**. Real M33
  flux/peak maps, contours and regional axes were generated. Small component
  fixtures exercised renzogram, isosurface, segmentation, survey, flux-cloud and
  catalogue visibility without repeating unrelated scientific or network tests.
  Checks include multiple selections, selected foreign components, no-selection
  behaviour, both view layers, all component families, native annotation hiding,
  legacy annotation migration, new-annotation visibility, individual hide reset,
  legend/main-axes interaction, automatic slices, save/reopen and re-registration.
- Eevee rendered two region annotations before and after hiding one owner.
  Numerical image checks confirmed only the hidden owner's annotation disappeared.
  Rendered output was visually inspected.
- `tools/review_stage13_region_figures.py`: **eight GUI assertions passed**.
  These cover panel placement, persistent Focus, multiple-region Hide,
  selection-free Reveal and their Undo/Redo behaviour. Panel, Focus and Reveal
  screenshots were inspected.
- `tools/check_stage12_annotations.py`: **43 regression assertions passed**,
  including beam geometry, text behaviour, selection, local Hide, parent deletion,
  fonts and saved-project reopening.

Initial component fixtures needed corrections to match real builder metadata.
The final integration run has no handler exceptions. The broader science,
performance and network suites were not rerun.

Retained evidence:
[integration results](../../docs/figures-stage13/checks.json),
[GUI results](../../docs/figures-stage13/gui-checks.json),
[Stage 12 regression](../../docs/figures-stage13/stage12-regression.json),
[panel](../../docs/figures-stage13/panel.png),
[Focus](../../docs/figures-stage13/focus.png),
[Reveal](../../docs/figures-stage13/reveal.png), and
[before](../../docs/figures-stage13/render-before.png)/[after](../../docs/figures-stage13/render-after.png)
renders.
