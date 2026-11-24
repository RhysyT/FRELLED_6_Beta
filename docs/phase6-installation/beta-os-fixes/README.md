# First beta OS fixes — 24 November 2026

Rhys reports successful Windows/Linux installers and satisfactory basic display,
velocity maps, 2D/3D switching, heightfields, multiple volumes, regions, spectra,
figures and particles. This batch addresses his first four smaller issues.
Changes are in production Python only. Extensions/installers were not rebuilt,
and no publication or push occurred. Native Linux confirmation remains pending.

## `viewer/panel_help.py` and `viewer/catalogue_help.py`

Opening help now restores the sidebar/title maintenance timer if it is absent.
The Windows GUI check reproduced the installed startup order by registering the
viewer, then loading the trusted development template with automatic scripts
enabled. Both original maintenance timers were absent after loading. The new
on-demand registration restored them and suppressed the Properties navigation
sidebar in two panel-help windows and the catalogue overview. This establishes
a platform-independent cause that can explain the reported Linux sidebar.
It does not establish that every Linux window-manager configuration behaves
identically.

[Nine GUI checks](gui-checks.json) pass, including timer cleanup and a further
registration/unregistration cycle. The [help screenshot](navigation-help.png)
was inspected. Existing window sizing and native title code are unchanged.

## `viewer/profile_bootstrap.py`

The directory property's update callback now requests a UI refresh of the
dialog's temporary popup region, captured during drawing. That region differs
from the ordinary area region. Its reference is cleared on invoke, execute and
cancel. Neither a generic operator `check()` nor tagging the ordinary region
for redraw resolved the reproduction, so those exploratory changes were removed.

The Windows check opened the actual directory browser from the first-run popup,
selected a different disposable folder, executed the browser, and supplied no
further mouse movement. The popup's draw callback received the new path and the
[screenshot](folder-after.png) visibly shows it. Cancelling cleared the region
reference without configuring a workspace or starting the viewer.
[Recorded result](folder-checks.json). The check observes the production draw
callback and uses Blender event simulation to open the directory browser.

## `viewer/map_layers.py`

Initial placement now reserves a full scene-unit interval against existing map
positions, using their stored Blender coordinates. Existing maps retain their
positions. Newly reserved positions also use the stored coordinate for the next
allocation.

The original exact-collision check used a tolerance of `1e-5`, smaller than some
float32 transform rounding errors. In the Windows reproduction, generating a
survey first and then flux at two fractional region depths placed both maps at
exactly the same Blender coordinate. A third depth correctly produced a gap,
matching the reported inconsistency between regions. Stretch can additionally
leave occupied positions between the original integer layer slots.

The [pre-fix receipt](maps-before.json) has two failed survey-first cases out of
68 checks. The expanded [post-fix receipt](maps-after.json) passes **83 checks**:
survey-first generation, multiple owners generated sequentially, five initial
stretch values, stretch changes before survey placement, map replacement,
additional products after stretch, zero collapse/restore, and manual translation.
These use actual Blender Objects with synthetic placement metadata and perform
no survey downloads.

The existing scientific-map regression also passes **82 checks**, covering
synthetic scientific arrays, map/legend generation, stacking, appearance,
replacement, save/reopen and cleanup. [Receipt](scientific-maps.json). Its first
attempt stopped before running because the new runner had not supplied the
root test-helper import path. Supplying it explicitly resolved that harness issue.
The printed out-of-cube rejection in the passing log is an expected refusal check.

The change applies when maps are generated. It deliberately does not relocate
already saved maps, including previously overlapping or manually moved maps.
Regenerating an affected map applies the revised placement. It remains possible
that the original Linux observation has an additional cause.

## `viewer/navigation.py`

The descriptive label now uses 72% of the header row. The remaining group holds
the complete "Auto" checkbox followed by the help icon at the original right
edge. This incorporates Rhys's correction: move "Auto" left and retain the
help icon's position. The default Windows template
[screenshot](navigation-panel.png) was inspected: the description, icon and
"Auto" text are visible. The nine GUI checks passed again after this correction.
Native Linux fonts/scaling still need confirmation.

## Check scripts and retained scope

`tools/check_beta_os_maps.py`, `check_beta_os_gui.py` and
`check_beta_folder_gui.py` reproduce the scenarios above.
`tools/run_beta_os_checks.py` uses the established development Blender with
existing, isolated configuration/scripts/datafiles/extensions directories and
redirected temporary/application-data paths. Disposable output is about **2 MiB**
under `../Beta Release Testing/OS1/`, routed through `work_paths`. Its anticipated
scientific-output path is checked below 240 characters before execution.
No dependencies were installed and no user preferences were saved.

The checks ran on Windows Blender 5.2.1 LTS, build `9e2066aef7ef`.
The full regression suite, native Linux runs and extension rebuilding were
outside this batch. Rhys explicitly deferred rebuilding until the other beta
issues are addressed. Future native checks use
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
