# Stage 31 — panel defaults and documentation review

Initial review: 9 November 2026. Documentation decisions and requested text
corrections: 10 November 2026. Feature development remains closed. The original
review findings below are historical suggestions, subject to Rhys's decisions
recorded here. They do not authorise functionality changes.

## Documentation decisions — 10 November

Rhys reviewed the report and supplied his own help-file corrections. Preserve
those edits as written. He reports almost all suggestions addressed, with two
help files deferred until CDS queries are available and he can inspect a loaded
table: `advanced-query-results.md` and `analysis-queries.md`. He has recorded
these outstanding items in his Roadmap and will revisit them before declaring
Phase 5 complete. CDS availability is user-reported, not rechecked in this task.
No placeholder table/interface was requested or created.

Accepted wording decisions superseding the original suggestions:

- PNG/PNGs may stand in casually for ordinary graphical images, with the
  typical-format clarification already supplied. Do not prefer "FITS image
  sets", which Rhys finds too easily confused with the FITS data itself.
- "Specify objects" is sufficiently clear as displayed. No label change is
  needed.
- Additional contours/surfaces/voxel help prose is unnecessary where the
  tooltips already cover it.
- Do not add an explanation of the recovery button's absence in healthy files.
- No further Shift+F or 50% throttle explanation is needed in recreation help.
- Keep the isosurface opacity tooltip as it is. The live controls and help
  provide sufficient explanation of the exceptions.

The three requested source corrections are implemented:

- Remove only the appended ` — PLACEHOLDER` from the "Pregenerated segmentation
  map" and "Vectors" map-choice tooltips. Their existing descriptions remain.
- Change "Run query" to "Basic query" in the NED-interface tooltip.
- Change "FITS Developer" to "FITS Management" in the Results-window guidance.

Validation was limited to parsing the three edited Python files and a standalone
comparison of the generated map-choice items against the previous commit. Only
the two requested tooltip suffixes differ, with item order, values and separators
preserved. The two label replacements were checked directly. No Blender,
database, headset or scientific checks ran. Await Rhys's new conversation for
the remaining issues. Stage 31 and Phase 5 are not declared complete.

## Panel presentation

The Management panels now declare these defaults, in order:

1. Project management — open
2. I Should Be Working — open
3. Safety limits — collapsed
4. Encoding controls — collapsed
5. Blender controls — collapsed
6. Visibility and selection — collapsed

The six Management panels use consecutive `bl_order` values 10–15. This keeps
their internal order while restoring the FITS tab order to Display, Analysis,
Figures, Management. The initial negative order values brought Management ahead
of the other tabs, which Rhys identified after the source-only check. The four
`DEFAULT_CLOSED` flags remain. Project management and recreation default open.
Blender may retain an existing area's expansion state or manual panel ordering,
so these declarations describe fresh panel defaults.

Validation: all 153 current viewer Python files parsed successfully. Static
assertions checked the six panel declarations, their order and collapse flags.
The tab-order correction was then checked in an isolated, empty Blender 5.2.1
GUI session. The [inspected capture](tab-order-check/management.png) shows the
four FITS tabs in the requested order, both open Management panels and all four
collapsed panels. [Metadata assertions](tab-order-check/result.json) passed.
The [check script](tab-order-check/check_layout.py) used TEMP configuration,
repository and management settings, disabled preference saving, loaded no FITS
data and closed its own window. Its first capture pass completed but the metadata
assertion incorrectly expected open panels to declare `bl_options`. The harness
was corrected to allow the absent default and rerun at a smaller session UI scale
to fit all six panels in the capture. No feature/scientific tests ran.

## Original review scope and marker search — 9 November

Read all 32 current Markdown help files in `FRELLED 6/docs/help/`, and reviewed
current viewer tooltip definitions, shared descriptions, dynamic action text and
relevant UI labels/drawing code. Legacy help and historical developer reports
were excluded. References below are relative to the repository root. Line
numbers identify the reviewed source on this date.

- Case-insensitive `placeholder`: two help passages, both in
  `advanced-query-results.md`, and two visible map-choice tooltip suffixes
  described below.
- Case-sensitive `CHECK`: no review markers found in current help/tooltip text.
  Source matches such as `CHECKBOX_HLT`, `CHECKMARK` and the FITS keyword
  `CHECKSUM` are identifiers, not unfinished documentation.
- Internal operator/function names containing `placeholder`, input-field hint
  arguments and the missing-help fallback are not counted as unfinished help.
  Several old mapping descriptions also contain the suffix internally, but
  their visible aliases remove it. The map-choice cases below do not.

Findings are grouped by file. Clear label mismatches are distinguished from
suggested additions and wording that merits clarification. This is a source
review, not a guarantee that every runtime tooltip or conditional layout has
been observed.

## Help files with findings

### `FRELLED 6/docs/help/advanced-query-results.md`

- Lines 11 and 15 contain explicit `PLACEHOLDER` instructions, respectively for
  participating marker results/appearance/limits, and HTML column selection
  versus preview sorting/paging.
- The table-preview section is only one sentence. Suggested additions: row and
  column paging, sorting, row-detail/back controls, cached results and the
  participation checkbox. These controls appear in the current Results UI.

### `FRELLED 6/docs/help/display-controls.md`

- Line 29 calls the visibility checkbox "Display FITS file". Its current label
  is "Show FITS" (`viewer/ui.py`, `show_fits`).
- Line 15 refers to the "Multi-volume display" tab. It is a panel in
  "FITS Display".
- Typos: "therfore" (line 11), "contol" (line 19).

### `FRELLED 6/docs/help/display-heightfields.md`

- Line 11 directs users to "Developer" / "Saftey limits". The current location
  is "FITS Management" / "Safety limits", on the "Heightfields" row.
- The same paragraph contains "resultion" and "resoltion".

### `FRELLED 6/docs/help/display-particles.md`

- Line 43 calls the percentile output fields "Export data range". They are now
  labelled "Manual data range" in Main data controls.
- Suggested additions: the minus button removes the selected component, and
  the refresh icon reloads its source after file/animation settings change.
  The help describes adding components but omits these companion controls.

### `FRELLED 6/docs/help/display-volumes.md`

- "Reload selected" is absent. It appears for independent multiple volumes and
  reloads the selected entry with the manual settings.
- The minus button is also undocumented. It removes the selected displayed
  volume, rather than deleting the original FITS file.
- Clarify that the stated rebuilding delay for reordering concerns independent
  volumes. Current paired-component reordering preserves the 3D display without
  rebuilding it. The existing statement that opacity/colour roles are independent
  of list order agrees with the source and does not need reversing.

### `FRELLED 6/docs/help/display-advanced.md`

- Line 11: "there spectral axis" should be "their spectral axis".

### `FRELLED 6/docs/help/display-import.md`

- The opening describes export exclusively as PNG. Other supported choices are
  float TIFF and EXR. "Image sets (normally PNG)" would accommodate all formats.
- "PNGS" in line 7 should be "PNGs" if retained.

### `FRELLED 6/docs/help/analysis-mapping.md`

- Line 122 says angular offsets use the "WCS" toggle. The current operation is
  to select "WCS" and enable the additional "Offset" checkbox. "Physical" is
  the alternative coordinate mode.
- Suggested additions: explain the "Flux results" button, which reopens stored
  results, and the "Selectable" region-axes control. Both are visible in the
  current mapping panel but not explained here.
- "Spectral colour range" is a heading for renzograms. For ordinary contours,
  the corresponding dropdown follows the spectral/data-level colouring choice
  without that heading. Qualifying the description would make it easier to find.
- Typos: missing closing quote after "Multiply" (line 23), "the the" (line 25),
  "otpion" (line 33), "conjection" (line 124), "abritrary" (line 151).

### `FRELLED 6/docs/help/analysis-queries.md`

- "Specify objects" is the row heading. The button itself says "Types (N)".
  Mentioning that caption would remove ambiguity.
- Suggested additions: "Delete objects", "Hide/Show markers" and
  "Hide/Show labels", plus "Cancel import" while an import is running. The help
  explains import appearance but not these management buttons.

### `FRELLED 6/docs/help/analysis-spectra.md`

- Suggested additions: "Open results folder", "Cursor to fit" and "Move to fit".
  The latter two use an accepted saved positional fit and are conditionally
  available. None is currently described.
- The manual link and MIRIAD comparison intentionally leave much of the
  underlying task to the external manual. No external manual or scientific
  behaviour was retested for this review.

### `FRELLED 6/docs/help/analysis-coordinates.md`

- "Save modifications" is referred to indirectly as a button "of the same
  name". Quoting its actual caption would make the last section clearer.
- The main-axis colour swatch next to "Hide" is not mentioned. A short note
  would complement the existing label/line-size explanation.

### `FRELLED 6/docs/help/analysis-regions.md`

- Line 27: "only those intersection" should be "only those intersecting".
  "the regions ordinary visibility state" needs a possessive.

### `FRELLED 6/docs/help/management-safety-limits.md`

- Lines 13–15 refer twice to "Limit vertices". No checkbox has that current
  caption. Use the "Apply" checkbox on the "Heightfields" row, with its
  adjacent "Limit" field.
- Suggested additions: explain "Contours/surfaces" and "Point cloud voxels",
  particularly that the latter limits newly generated editable voxel maps.
  The current prose focuses on heightfields, import objects and survey images.
- Typos/grammar: "an 6GB", "a an", "Segementation"/"segementation",
  "adjustement", "FRELLED prompt's", "allowed form external surveys".

### `FRELLED 6/docs/help/management-projects.md`

- Repeated references imply that all managed FITS image sets are PNG, including
  inspection/recovery. The supported set now includes TIFF and EXR. Prefer
  "FITS image sets" where the format is not specifically relevant.
- Suggested addition: quote "Move to project" and "Centralise data" when
  describing the main one-click movement control (line 43).
- "Recover missing image sets" is conditional on detected missing sets. Saying
  when it appears would help users who cannot find it in a healthy project.

### `FRELLED 6/docs/help/management-recreation.md`

- Line 13 can imply that "Shift+F" starts FRELLED's custom flight mode. The
  current custom operator is launched by the panel, and registers no keyboard
  shortcut. Distinguish Blender's keymap-dependent native navigation shortcut.
  No keymap or headset session was tested.
- The same paragraph states the cube-crossing time without mentioning the
  throttle. That timing applies at 50% throttle and uses the longest displayed
  cube dimension, including stretching. The tooltip already states this.
- Typos/grammar: "Occulus" → "Oculus", "automatically set" → "automatically sets".

### `FRELLED 6/docs/help/figures-annotations.md`

- Line 22: "deactive" should be "deactivate".

### `FRELLED 6/docs/help/figures-regions.md`

- Line 5 describes "Focus on selected" as an exception for "the one" selected
  region. The source preserves all selected regions. Reword in the plural so
  it does not imply a single-selection restriction.

### `FRELLED 6/docs/help/advanced-query-getting-started.md`

- Line 31: "retrive" should be "retrieve".

The other current help files had no clear additional label/marker issues in
this review. Minor formatting differences such as "Half-precision" versus
"Half precision" were not treated as missing controls.

## Tooltip and nearby UI text findings

### `FRELLED 6/viewer/mapping.py`

- `PRODUCT_ITEMS` (lines 56–62) still appends ` — PLACEHOLDER` to the
  "Pregenerated segmentation map" and "Vectors" menu-entry descriptions.
  Both choices have implementations. These are genuine visible leftover
  markers, unlike the stripped descriptions on their appearance controls.
- The isosurface opacity tooltip (line 269) says lower levels grade down to
  0.1. The help already explains exceptions for a single level and maxima
  below 0.1. Consider reflecting those exceptions in the tooltip too.

### `FRELLED 6/viewer/queries.py`

- Line 136: the NED-interface tooltip refers to "Run query". The visible button
  is "Basic query".

### `FRELLED 6/viewer/catalogue_queries.py`

- Line 1659: Results-window guidance says marker limits are in "FITS Developer"
  → "Safety limits". The actual tab is "FITS Management". This is nearby help
  text in the UI rather than a hover tooltip, but has the same navigation issue.

The initial review changed no help text, tooltip text, button captions or
functionality. The 10 November follow-up above records Rhys's subsequent edits,
decisions and the three authorised source corrections. His help and Roadmap
contents were preserved without further editing.
