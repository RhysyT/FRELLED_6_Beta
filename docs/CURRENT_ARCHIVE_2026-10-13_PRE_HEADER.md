# Current handoff — 2026-10-13

## Current scope and next action

Stage 10, Stage 10a and Stage 10b remain complete and accepted. Stage 10c's
[first feature set](../FRELLED%206/docs/FIRST_STAGE10C.md) is now accepted in full:
main axes width, Coordinates layout, Auto Navigation, the Sparse factor label and
full help windows with icons inside panel bodies.

The first of Rhys's final two requests, [region operation histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md),
is implemented, checked and accepted without changes. Rhys will start a new
conversation for the final Stage 10c feature. Await that bounded request.
Do not implement other roadmap work automatically. Neither roadmap was
edited. Detailed evidence and test incidents remain in feature reports. The
[pre-10b handoff](CURRENT_ARCHIVE_2026-10-12_PRE_STAGE10B.md) preserves earlier context.

## Region operation histories

External source is `FRELLED 6/viewer/region_history.py`. New operations create
`<region>_maps.json` or `<region>_queries.json` under `FRELLED 6/Regions`, alongside
Mbspect. Each file retains an indented JSON history array with UTC ISO timestamps,
descriptive operation names, state and parameter snapshots. Standard region names
keep simple filenames. Unsafe names/case collisions are separated, preserving the
original name in JSON. Histories follow names used for operations. Rename/delete
does not move/delete earlier files. Same-named regions across viewers share records.

All map generators use a snapshot decorator. Successful synchronous maps log
completed settings. Survey jobs log submitted settings. Basic browser/object queries
log submission, with combined requests creating one entry per region. Advanced
downloads retain filters, mappings/columns, budgets and exact builder/expert ADQL.
Explicit cached updates/evaluation/marker application log their settings and
suppression parameters. Automatic previews, discovery, result paging, cursor-only
queries, live appearance edits and region transformations do not log. Spectral
analysis keeps existing Mbspect records. No restoration UI or controls were added.

Writes preserve earlier entries through temporary-file flush/fsync and atomic
replacement. Corrupt/unrecognised histories are retained with a warning. File-write
failures appear in console/panel status without cancelling generated maps or launched
queries. A lock serialises appenders within Blender, not independent Blender processes.
Submitted records do not claim remote success. Details and examples are in the report.

The history feature passed 141 background Blender 5.2.1 assertions and eleven-module
syntax parsing. Ten actual map types were generated for two regions on a small WCS
fixture. Survey/browser/catalogue dispatch used deterministic offline fixtures.
Checks covered snapshot/append preservation, name safety, two files per region,
excluded actions, atomic/corrupt/read-only failures, continued operations and
registration cycles. Blender exited normally. Evidence is under
`FRELLED 6/work/stage10c/region-history-2026-10-13/`, with failed attempts preserved
and `latest-run.txt` locating sample JSON. Test histories do not populate production
Regions. No scientific/query algorithm or UI layout changed.

## Accepted Stage 10c first set

Coordinates has saved live main-axis "Line width", independent of region axes,
beside the internally labelled "Label size" slider. "Sky coordinates" sits above
the dropdown/"Redraw" row. Advanced import's "Sparse factor" label is external.

Navigation's saved "Auto" defaults off, retaining manual behaviour including immediate
pixel placement. On synchronises cursor, decimal/triplet sky coordinates, spectral
value/title and pixels. Guarded callbacks and the viewport timer avoid recursion,
reading after slice locking. Source/convention/sky changes and cursor actions refresh
consistently. 2D/sparse snapping takes precedence. Unavailable source/WCS or zero
stretch report their limits.

Help icons occupy the first body row and hide when collapsed. They open scrolling
native Properties windows with "Close help". Fourteen grouped PLACEHOLDER templates
and preserved Region mapping guidance live in `FRELLED 6/docs/help/`. Windows reread
files on redraw, reuse pages and return to the top. Advanced-query help is unchanged.
Unregister restores native panels/keymaps. Initial checks passed 178 M33, 42 sparse
2D and six GUI assertions. Help windows passed 60 background/64 GUI assertions.
The cosmetic placement passed two GUI assertions and nine-module syntax parsing.
Screenshots and incidents remain in the first-set report and Stage 10c work folders.

## Retained implementation and accepted Stage 10b decisions

External Python under `FRELLED 6/viewer/` stays authoritative. Reopen to import
changes. Launchers preserve preferences/keymaps and enable trusted project startup.
Coordinates/Navigation use the right TOOLS region, toggled by N. Other panels use
the left UI region, toggled by T. Native panels are reversibly filtered only in
FRELLED scenes. Both sides retain busy controls. The empty template stores 400-pixel
right and 509-pixel left regions. Older saved cubes may need manual right-panel widening.

The first successful redraw after changing Analysis FITS preserves an existing XY
layout with new coordinates/bounds. Subsequent, non-XY, settings-only and import-time
redraws reorient normally. Failure retains previous axes. Appearance endpoint soft
ranges adapt to current values. Typed Min above Max retains a Min-only floor until
lowered/reset. Max keeps the full export range. Floors persist per dataset/volume/mode.
Dragging adapts to the soft span. Opacity/Clip alpha increment by 0.01.

Peak cursor reads Display, while navigation uses Analysis. In 2D the perpendicular
cursor coordinate follows original sparse indices and spectral stretch. One selected
region centres view buttons on its nearest plane. Lock projection takes precedence.
Hidden regions can be temporarily revealed/selected. Saving packs owned textures.
Alt+B masks tagged materials using the largest viewport, suspending masks for renders.
Subsecond RA ticks, label spacing/rotation, hidden-FITS redraw, quiet console progress,
busy-state painting and movable planar maps remain accepted.

Stage 10b reports retain details:
[axes/busy](../FRELLED%206/docs/GUI_STAGE10B.md),
[navigation](../FRELLED%206/docs/NAVIGATION_STAGE10B.md),
[selection/saving/clipping](../FRELLED%206/docs/REFINEMENTS_STAGE10B.md),
[final layouts/ranges](../FRELLED%206/docs/FINAL_STAGE10B.md).
Earlier checks, template backups and incidents remain there. No large-cube benchmark
was repeated.

## Cross-cutting limitations

Stage 10a, M0–M7 and Stage 9 remain accepted. Session preferences restore on unregister.
Long scientific operations remain synchronous after disabled controls paint. Native
dialogs/editors are outside the busy guard. Split viewports cannot clip independently.
Simple region-coordinate rows remain unsupported, with the 15-field format retained.
M33's BUNIT is Data Value. Unit reinterpretation and warning-restoration developer
controls are deferred. Baseline masks do not exclude FITS voxels. Pre-Hanning records
prior smoothing without resampling. Position fitting awaits reproducible unexplained
failures. Existing WCS/beam/historical-library limits and Sum flux placeholder remain.
Protected data, legacy installations, previous evidence and normal preferences are preserved.
