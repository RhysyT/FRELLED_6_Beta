# Project declaration with central images — 27 November 2026

Rhys requested removal of the central/project placement popup when declaring a
project after loading a cube. He explicitly retained the rarer placement prompt
for images borrowed from another project. No extension or installer was rebuilt.

## `viewer/project_management.py`

`FRELLED_OT_declare_project.invoke` now opens the placement dialog only when
loaded image sets reside outside both the central repository and the selected
project's `Assets/Cubes`. With central images it proceeds directly through the
existing `finish_declaration(action='KEEP')` path. The project is still declared
and its viewer saved automatically. Existing central images are referenced in
place. The unused central-image dialog branch was removed.

The foreign-image declaration dialog still offers "Centralise data", "Move to
project" and "Don't move". The separate `jobs.begin_export` reuse dialog remains
unchanged: it appears when a project is already assigned and a load reuses image
sets stored in another project. Reusing central images or casually reusing images
without a project does not invoke that dialog. Declaring a project later can
still prompt when the already-loaded images belong to another project.

Manual "Move to project" and "Centralise data" remain available, with their
existing confirmation and relocation behaviour. New exports made with a project
already declared continue to use its `Assets/Cubes`. No bundle ownership,
registry, scientific sampling, recovery or shared-file deletion policy changed.

## Check tools and validation

`tools/check_beta_project_declaration.py` passed [18 actual GUI-context checks](checks.json)
in Windows Blender 5.2.1. It exported a synthetic 2 × 3 × 4 cube to the isolated
central repository, then assigned a project through the production directory
field. It verified absence of the placement dialog, automatic saving, identical
image references and PNG bytes, no duplicate project PNGs, and the available
manual move action. Executing that action preserved bundle IDs and pixel bytes
while moving the test-owned images into the project.

The same check then verified the foreign-image declaration dialog and loaded
the same source in a second project to verify the separate reuse-location popup.
Both prompts were cancelled. The inspected screenshots show
[automatic saving with central images](saved-with-central-images.png) and
[retained cross-project reuse](cross-project-reuse.png).

The initial harness tried to load immediately after reopening the template in
the same timer callback, losing Blender's window context. Separating those steps
resolved the harness issue; no additional production fix was required.

`tools/review_stage27_management.py` was adjusted to expect automatic central
retention and use the existing explicit move action where later fixture steps
need project-owned images. `tools/check_stage27_management.py` has an updated
assertion label. Those complete older suites were not rerun. All four
affected/check Python files passed syntax parsing, and scoped whitespace checks
passed.

Final output is retained in `../Beta Release Testing/OS1/decl2/`, with existing
isolated Blender resource directories, management settings and image repository.
Generated paths are below 240 characters. Normal preferences, supplied FITS
inputs and durable user/project assets were untouched. Only test-owned images
were moved. Task-owned Blender windows exited. No cleanup or push was performed.
Native Linux and Rhys's practical review remain pending. The known native
executable is `/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
