# Stage 31 — project-folder prompts

10 November 2026. The accepted follow-up is implemented and recorded in
[Casual analysis and optional histories](CASUAL_ANALYSIS.md). The audit below
describes the preceding requirements and the initial silent-creation correction.

Rhys requested an audit before deciding which project-folder
requirements to remove, and prohibited silent project creation. Only the silent
creation bug and the affected prompt coverage were changed. The other existing
requirements below remain for discussion. No central-repository expansion.

## Initial findings and decision candidates (before the accepted follow-up)

The common `project_folder.output_operation` decorator checks the assigned
directory before invoking an operation. Without a usable folder, interactive
Blender offers the existing setup dialog. Cancellation abandons the operation.
After explicit folder declaration/save, the original action can resume. In
background Blender the same guard refuses the operation instead of opening UI.

| Operation currently requiring a project | Actual external output or dependency | Assessment |
| --- | --- | --- |
| Generate region axes | `Regions/<region>_maps.json` history. Axes and labels are Blender objects. | Folder needed for the current history policy, not for the axes. Candidate to relax. |
| Generate integrated/peak flux contours, renzograms or isosurfaces | Same history files. Geometry/materials are internal. | Same candidate. |
| Generate integrated flux, peak flux, moment 1 or moment 2 maps | Same history files. Scalar images and colour schemes are generated in memory and packed. | Same candidate. Image maps do not inherently require external PNGs. |
| Generate segmentation maps | Same history files. Reads the selected existing mask FITS, generates internal meshes. | Same candidate. Reading an existing input does not require a project output folder. |
| Generate vectors | Same history files. Reads the selected existing table, stores vector snapshots in mesh attributes. | Same candidate. |
| Sum flux for cuboids/arbitrary regions, recalculate, generate flux voxel maps | Same history files. Results are also JSON properties on Blender objects. Voxel maps are meshes. | Calculation/display could work without a project if history writing were changed. |
| Generate survey maps | Download cache in `Assets/Surveys/`, plus region histories. Disposable worker files use Testing. Display images are packed after download. | Keep the project requirement under the current storage design. |
| Run Basic query, for regions or the cursor | Web destinations generate an HTML index in `Assets/Query links/`. Regional queries also record history. Marker imports use disposable workers and retain catalogue results for saved query inspection. | Keep for the present implementation. Even a single directly opened web destination currently generates the index. |
| Advanced query: apply a non-Custom preset, search tables, load columns, download/update, preview, create markers, HTML | Requests, worker logs, metadata, downloaded/cached tables, manifests, filtered views and HTML under `Assets/Catalogues/job-*/`, plus applicable region histories. | Keep under the current storage design. Table/column discovery also writes external products. |
| Mbspect Quick or Full | `Mbspect/` inputs, measurements, spectra and diagnostics. Plot destinations also use the project. | Keep. |
| Export region masks | BlenderMask/WCSMask/QuickCat files in the explicitly selected destination. The project provides the default `Regions/` directory. | Candidate to relax: its own directory chooser already supplies a destination. |
| Save flux results | ASCII report at the explicitly selected filename. The project provides the default `Regions/` directory. | Candidate to relax: its own file chooser already supplies a destination. |
| Rename a region with spectral results and an assigned project | May rename associated `Mbspect/` products. Only gated when a project is already assigned. | Appropriate availability check. Ordinary region renaming does not request a project. |
| Prepare display animation | `Animations/` package, setup blend, recipe, summary and runner files. | Keep. Now prompts instead of silently assigning a project. |

The broad map guard gates **every** Generate action and the three flux calculation
actions. Select/delete/visibility operations do not request a project. Creating
regions, importing existing regions, main display axes and ordinary FITS loading
do not require one. FITS image exports retain the accepted central/project image
storage contract.

Other destination controls are distinct from first-write setup:

- Saving a viewer has its own file chooser and explicitly establishes its project.
  Defining a project folder and moving central PNG sets into a project are explicit
  management actions, not extra analysis requirements.
- Figure export has its own file chooser and works without a declared project.
  `Figures/` is only the preferred default when one is assigned.
- Camera animation uses a selected output filename if supplied. Its default is
  project `Movies/`. With neither available it reports the missing folder instead
  of opening first-write setup. This path does not silently declare a project.
- A relative display-settings filename needs a project to resolve against, or a
  saved blend for Blender's `//` paths. An absolute filename does not.
- The noninteractive animation-config worker can derive a project from its
  explicitly supplied package destination when no project was supplied. This
  command-line construction path has no UI prompt and was not changed. It is
  separate from interactive "Prepare animation" and the removed Testing fallback.

Recommendation for a follow-up decision: let internal maps/calculations work
without a declared project, with an explicit policy for their histories. Skipping
history until a project exists is a smaller change than storing and later flushing
unsaved histories. Neither policy has been implemented here. Exports with their
own destination chooser are a second, independent candidate. External catalogue,
survey and animation products can retain project ownership without broadening
the central image repository.

## Silent-creation correction

`project_assets.ensure_project` previously created a timestamped
`Testing/Projects/` directory and assigned it without consulting the user. It now
only validates an existing declaration. No caller can use that helper to create
a fallback project.

Advanced-query prompt coverage now includes metadata discovery and cursor work,
not just selected-region actions. Selecting Custom database, editing filters,
selecting cached results and ordinary cached-result browsing remain ungated.
Background callbacks that need a new external evaluation cannot silently create
a project either. An unavailable project is not recreated.

The same fallback was reachable from Basic cursor queries and display-animation
preparation. Their UI entry points now use the existing setup prompt too. This
addresses the same bug beyond the initially reported advanced query. Scripted
entry points must explicitly declare a project before requesting these outputs.
Survey generation was already guarded by the map operator.

## Validation

[Focused offline script](../../../tools/check_stage31_project_prompts.py):

- [23 background assertions](project-folder-checks/background-checks.json):
  low-level refusal before worker launch, all ten affected operator cases,
  project-free filter/Custom editing, explicit project use, discovery dispatch and
  refusal to recreate an unavailable folder.
- [27 native UI assertions](project-folder-checks/gui-checks.json): prompts and
  cancellation for the eight advanced actions, Basic cursor query and animation
  preparation. Table search replayed exactly once after explicit assignment.
- Inspected [table-search setup](project-folder-checks/table-search-prompt.png).
  Native cancellation used simulated Escape events. Replay used an explicit API
  folder assignment, not mouse interaction with the native directory chooser or
  its automatic save. Those existing chooser/save internals were unchanged.

Checks used isolated TEMP configuration, management settings, image repository
and disposable work paths. No FITS data, network requests, science calculations,
normal preferences or user projects were used. An initial UI invocation lacked
`--enable-event-simulate`; the corrected run passed. The background log contained
an extension-cache permission warning, independent of the checks. Syntax parsing
and scoped whitespace checks also passed. The full regression suite was not run.

Source changes are confined to `project_assets.py`, `catalogue_queries.py`,
`queries.py` and `display_animation.py`. No map/history/export requirement was
removed and no user help wording was edited.
