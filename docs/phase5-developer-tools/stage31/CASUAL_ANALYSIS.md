# Stage 31 — casual analysis and optional histories

10 November 2026. Rhys accepted the follow-up to the
[project-folder audit](PROJECT_FOLDER_AUDIT.md). Internal analysis should be
available for casual use without declaring a project. Long investigations keep
automatic histories when a project has already been assigned.

## Accepted behaviour

- Generating axes, integrated/peak flux and moment maps, contours, renzograms,
  isosurfaces, segmentation, vectors and flux voxel maps no longer opens project
  setup. Cuboid/arbitrary flux calculations and recalculation follow the same rule.
- With no declared project, those operations write no history JSON and issue no
  missing-history warning. Their normal Blender objects, packed images and flux
  result properties remain available. There is no deferred history buffer.
- With a project already declared, newly performed operations append histories
  in its `Regions/` directory as before. Declaring a project later does not create
  histories for earlier casual operations. If an assigned directory is unavailable,
  the existing history-writing error handling remains, without silently creating
  a replacement project or interrupting internal analysis with a folder prompt.
- Survey generation, Basic/Advanced queries, Mbspect and prepared animations
  retain their existing project requirement. The preceding silent-creation fix
  remains in place. The central image repository has no new responsibility.
- Region-mask and flux-result exports open their own destination choosers
  directly. With a project assigned, the default is its `Regions/` directory.
  Without one, region export remembers its previous destination, otherwise uses
  the saved blend's directory or the home folder. Flux export uses the saved
  blend's directory or the home folder. Choosing an export destination does not
  declare a project.

Implementation is limited to `viewer/mapping.py`, `region_history.py`,
`regions.py` and `flux_sum.py`. The mapping operator gates only survey generation.
The history decorator skips parameter capture without a project, and the common
map-record writer also skips logs from flux/vector paths. Query history behaviour
is unchanged. The two export operators no longer have the project-setup decorator.

Two related wording/default corrections accompany the change: the flux-results
notice no longer claims that all results are saved in region histories, and a
fresh region export defaults to the home folder rather than the installation.
Rhys will update Project management and related help. No help files or Roadmap
contents were edited in this task.

## Validation

All checks used isolated TEMP configuration, management settings, repository and
work paths. No normal preferences, user projects, supplied FITS or central PNGs
were modified.

- [102 background assertions](casual-analysis-checks/background-checks.json),
  from [the focused script](../../../tools/check_stage31_casual_analysis.py):
  actual generation of all 12 internal map types both without and with a project,
  no casual histories/warnings/project assignment, packed image maps, all three
  flux calculation actions, one appended record per subsequent project operation,
  no retrospective histories, both explicit exports and assigned-project defaults.
  A deterministic 8×8×8 synthetic FITS cube supplies contour/surface crossings,
  with a small mask and two-row vector input. No slice image cube was generated.
- [14 native UI assertions](casual-analysis-checks/gui-checks.json): actual axes,
  contours, image map and flux generation without project setup, direct export
  browsers, home-folder defaults, cancellation and no histories. Inspected both
  [region export](casual-analysis-checks/region_export.png) and
  [flux export](casual-analysis-checks/flux_results_save.png) captures. Chooser
  cancellation was automated, while writes at explicit destinations were checked
  in background Blender.
- Retained external-output guards passed
  [24 background](casual-analysis-checks/external-background-checks.json) and
  [29 native UI](casual-analysis-checks/external-gui-checks.json) assertions through
  [the prompt check](../../../tools/check_stage31_project_prompts.py), now also
  covering survey generation. Includes low-level refusal, cancellation and a
  resumed table search. Network launch is mocked in these prompt checks.
- The maintained [project-folder regression](../../../tools/check_project_folder.py)
  passed [26 assertions](casual-analysis-checks/project-routing-checks.json) with
  supplied M33/NGC2903 paths, actual Quick Mbspect worker, project histories,
  exports, README preservation, save/reopen and a copied disposable project.
  Its old expectation that casual flux must be blocked was updated.
- Changed Python files parsed and scoped Git whitespace checks passed. The full
  regression suite, live catalogue/survey requests and broad rendering/scientific
  parity checks were not run. Early direct routing-check invocations lacked the
  runner's `tools` import path. The corrected invocation passed. Background logs
  retained the unrelated extension-cache permission warning.

The historical `review_project_folder.py` GUI recipe assumes the superseded
all-writes prompt policy and was not run. The focused Stage 31 scripts above cover
the current interactive policy. The maintained routing check remains registered
in the regression manifest.
