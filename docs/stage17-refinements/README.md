# Stage 17 initial refinements — 23 October 2026

This is the first assigned group of Stage 17 changes. Stage 17 and Phase 3
have not been declared complete. Work remains local on `phase3-project-assets`.

## Behaviour

- The existing "Redraw" operator also reorients axes belonging to selected
  regions, using the same principal-view choice as main axes. Unselected region
  axes retain their previous orientation. Generation still starts in XY, and
  appearance/stretch updates preserve the last explicit redraw orientation.
  New snapshots retain coordinates for all three projections. Older XY-only
  snapshots acquire the other projections on demand from their original source,
  coordinate settings and saved bounds. They need that source file available
  for this first upgrade. Additional text objects are allocated when required.
- Both RA tick-label rows rotate together if either has less than one zero
  character of horizontal clearance between adjacent labels. Bounds and the
  zero character are measured with the actual Blender font and size.
- Spectral "Width" now mentions "flux reconstruction and position fitting".
  The empty "Manual masks" field shows the native placeholder
  "Mask pairs e.g. [123, 456]". Its stored value remains empty.
- Spectral plot descriptions retain four significant figures but expand numbers
  between 0.001 and 1,000,000 inclusive into grouped decimals, for example
  `11,330`. Major graph ticks use the same thresholds with sufficient precision
  for closely spaced ticks. Zero stays decimal. Extraction and saved scientific
  measurements are unchanged by this presentation formatting.
- "Main display options" has a reset-arrow button next to its font label.
  The font chooser also contains "Restore Blender internal font". Both restore
  all text styles and recompute label/colour-bar spacing. The chooser button
  closes the browser after resetting. New text uses the internal font.

## Validation

`tools/check_stage17_refinements.py` passed 34 focused checks in background
Blender 5.2.1. It used supplied M33 for axes and a small generated spectrum for
plotting. Checks cover selected/unselected/no-selection redraw, XY/XZ/ZY,
older snapshot upgrade and extent preservation, label-pool capacity, orientation
retention, non-overlapping RA rows with sub-zero-width gaps, both-row rotation,
sufficient-spacing behaviour, text restoration, custom/internal/new-text fonts,
tooltip/empty-mask state, formatting boundaries and printed line-centre/tick
formatting. The generated spectrum PNG was inspected.

`tools/review_stage17_refinements.py` passed four native GUI check groups in an
isolated configuration: panel drawing, actual XZ-view redraw, font browser
drawing, and reset from browser context followed by browser closure. The figure
panel, spectral placeholder, XZ axes, browser button and restored-font panel
were inspected. Review-only panel filtering is not saved or part of the product.

The first background attempts corrected invalid test region names and a
missing synthetic FITS WCS header. Initial GUI captures were obscured by the
isolated first-run screen and an unsupported launch flag. A later review-only
panel filter hid the category expected by runtime setup. These harness issues
were corrected before the final passing captures. No product changes were made
for those failures. GUI fixture generation emitted the expected history warning
because it deliberately has no project folder. No project was saved.

Disposable evidence is under `%TEMP%/FRELLED-stage17/Stage17 refinements/`, using
`viewer.work_paths` with `FRELLED_WORK_DIR` set. The two JSON summaries and selected
PNGs are retained alongside this report. Isolated preferences are under that
temporary root's `config/`. No normal Blender preferences were saved.

Broad science/performance/provider suites were not rerun. Native mouse clicks,
undo/redo and saved-project reopen were not separately exercised for this group.

## Retained evidence

- [Focused checks](checks.json) and [native GUI checks](gui-checks.json)
- [Spectral panel](spectral-panel.png), [font browser](font-browser.png),
  [restored font and XZ axes](font-restored.png), [spectrum plot](spectrum.png)
