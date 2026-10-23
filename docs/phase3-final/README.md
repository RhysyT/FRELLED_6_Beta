# Phase 3 final changes — 23 October 2026

Rhys declared the six Figures help entries complete after the documentation
review. He requested two final changes and a local commit including the help.
Earlier Stage 17 and physical-axis refinements have passed his manual review.

## Final changes

"Side labels" now classifies numerical labels against the axes layout's own
right/up directions. It uses the same classification that already places titles
on the bottom and left. The earlier fixed world-X/world-Z test only worked for
XY. The new classification covers XY, XZ and ZY, including their opposite viewing
sides. It leaves tick marks, box geometry, titles and scientific coordinates
unchanged. Turning the option off restores numerical labels on both sides.

The prepared-animation path field in "Animate ALL THE THINGS!" now uses Blender's
native placeholder, "Load a prepared animation setup here". This is display text,
so the stored path remains empty until a setup is supplied. Empty-field Run
continues to report "Prepare or open an animation first" without starting a worker.

The local completion commit includes Rhys's six finished help files:
Main display options, Region annotations, Region/figure management, Figure setup,
Advanced camera/animation control and Animate ALL THE THINGS!. Trailing whitespace
was cleaned for the commit. His accepted practical wording and approximate
examples were retained. The guide and parameter-reference links remain in place.

## Validation

`tools/check_phase3_final.py` passed 87 checks in Blender 5.2.1 using supplied M33.
For both WCS and physical axes it checks six signed viewing directions:
selected-region Redraw, top/right labels hidden in viewport and render flags,
bottom/left numbers retained, box/ticks/titles retained, another redraw preserving
the checked state, and unchecking restoring labels. It also checks the unselected
region's layout, retained scientific models, empty-field Run behaviour, all six
completed help routes through the native parser and saving the disposable fixture
through `viewer.saving.save_project`.

`tools/review_phase3_final.py` passed six native GUI checks: saved/reopened state,
XY/XZ/ZY Redraw and the path remaining empty after panel drawing and redraws.
The three views and visible placeholder were inspected. The first ZY screenshot
put its left labels behind the factory sidebar, so the review-only framing was
adjusted to pan along the view's right vector and the captures repeated.

The GUI used an explicitly asserted isolated configuration with preference
autosaving disabled. No normal preferences were saved. Disposable files/logs are
under `%TEMP%/FRELLED-phase3-final/`, through `viewer.work_paths`. Earlier stage
evidence and supplied data were preserved. Broad scientific/performance/provider
suites, figure-export rendering and animation rendering were not rerun for these
two changes. The checks cover the object visibility used by those render paths.

## Evidence

- [Focused checks](checks.json), [native GUI checks](gui-checks.json)
- [XY and placeholder](side-labels-xy.png), [XZ](side-labels-xz.png), [ZY](side-labels-zy.png)
