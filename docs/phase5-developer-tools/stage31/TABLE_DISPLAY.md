# Stage 31 catalogue display conventions and help review — 12 November 2026

Accepted by Rhys, including the final refinements below. Stage 31/Phase 5 remain
open for final bug checks in his next conversation. No push authorised.

## Requested changes

The expanded column mappings now include Rhys's sentence:
"Select those as given in the source table, not the conventions used in FRELLED –
they will be converted automatically." The footer identifies these as source-table
definitions and retains the observer-frame limitation.

The Results list now uses checkbox symbols throughout. The selected result is
shown checked because it always participates, while the other rows retain their
existing participation checkboxes. Only the selected-row icon changed. Selecting
a row, including other results, marker updates and nearby-object filtering keep
their existing behaviour.

## Portable HTML display

The HTML snapshot receives the current Analysis sky, spectral, rest-frequency and
FITS settings. `viewer/catalogue_display.py` interprets the effective result mapping,
including source units and spectral convention. It prepares ICRS/Galactic sky
coordinates, canonical redshift and the current axes representation. Astropy
performs sky transformations. Native sky axes retain the FITS celestial frame
and equinox. The vector spectral conversion agrees with the scalar navigation
conversion for Default, FELO, VELO, Relativistic, Frequency and Redshift.

`viewer/catalogue_display.js` is embedded in the standalone page. It supplies:

- Source-table, equatorial ICRS, Galactic and available native-axes sky choices.
- Decimal degrees or sexagesimal formatting. Equatorial longitude uses hours,
  while Galactic longitude uses degrees. Latitude keeps its sign. Carry and
  longitude wrap are handled after display rounding.
- Source-table spectrum, current FRELLED axes, redshift, FELO optical velocity,
  VELO radio velocity, relativistic velocity and frequency. Velocities use km/s.
  Frequency uses the explicit editable rest frequency and selected frequency unit.
  Switching frequency units preserves the physical rest value. No rest line is
  invented when axes settings are unavailable.
- Dynamic column headings, units and sort labels. Search uses displayed values,
  while numerical sorting uses the converted numbers. Source column names remain
  visible in the definitions. Missing values stay blank, including absent redshifts,
  while zero and approaching velocities remain valid.

Defaults follow the current absolute axes choices at page generation. Browser
choices and saved pages work offline. "Save HTML page" preserves conversion
choices, rest frequency, visible columns, sorting, search, pagination size and
column widths. Reload does not duplicate the generated axes options.

"Save displayed CSV" exports visible columns for all browser-matching rows across
pages, using current conversions, headings and sorting. "Save source CSV" and
the VOTable buttons retain catalogue values and all FRELLED-filtered rows. Large
integer identifiers remain strings in the browser payload. Raw table cells,
mapping settings and downloaded catalogue files are not rewritten by display
changes.

These are coordinate/convention conversions, without an observer-frame correction.
Spectral values retain their catalogue reference frame. Pixel/offset axes are not
applied to the table's absolute celestial coordinates, and the page explains this
when those axes are selected. Conversion controls are disabled if the needed
mapping is absent or invalid. Source data remains inspectable. Unsupported native
spectral quantities fall back to the available labelled choices with an explanation.
Large-table browser performance and every native FITS spectral type remain untested.

## Help review

Rhys clarified that corrections should apply to the help, rather than changing
functionality to match his descriptions. His two updated pages are included, with
these corrections:

### `advanced-query-results.md`

Corrected "markers objects", "exisitng" and "one settings". Described selected
and checked results, their parent regions and the current marker-update behaviour.
Applying the same cached result updates its own group and preserves that group's
appearance, while other results' groups remain. This was a documentation correction.
Added only a coordinate-display placeholder for Rhys's new help wording.

### `analysis-queries.md`

NED/SIMBAD browser results are external pages linked through an index where needed,
rather than one combined downloaded catalogue. Advanced builder queries of the
main NED/SIMBAD object tables also inherit basic type/redshift/range and survey-name
exclusion filters. Modern NED browser queries allow a 1-degree enclosing radius,
Classic allows 5 degrees, and marker imports use a separate table query. Specified
which services use the "Survey mirrors" controls, independent SIMBAD selection
and NED's original service. No query or marker functionality changed for this review.

## Validation

Final refinements: the NED oversized-region message retains its first sentence.
Its second sentence is now `Reduce "FOV", deselect NED, or use "Advanced query".`
Both Modern and Classic error paths were exercised and their exact messages
inspected. The HTML "Rest frequency" label, entry and unit dropdown now occupy
a separate block row. Geometry was checked and captures inspected at 100% and
150% browser zoom: [zoom capture](table-display/html-zoom150.png),
[measured layout](table-display/layout-checks.json). The existing scientific
fixture regenerated successfully with 24 checks. Broader checks below were not
repeated for these two small edits. Rhys completed the Results help's coordinate
description, which is included verbatim in this follow-up.

- New scientific display checks: **24**. Source hourangle/radian and velocity-unit
  mappings, both sky directions, FK5/equinox, all six axes spectral modes against
  navigation, missing/zero/approaching values, empty/unmapped/invalid mappings,
  original VOTable units, long IDs, current axes-file selection and portable payload.
- Isolated headless Edge/Playwright: **24**. Conversion controls and values,
  formatting/wrap, frequency/unit changes, raw values, displayed CSV, saved HTML
  reload, source-native defaults/equinox labels, sorting, empty/unmapped tables,
  unique axes options and no JavaScript errors.
- New native Blender checks: **6**. Axes settings in HTML requests, actual worker
  HTML generation, unchanged selected/checked participation and checkbox-only list
  rendering for selected, checked and unchecked results.
- Existing numerical core **86**, TAP transport **46**, HTML export integrity **10**,
  offline mirror/empty-result **23** and Blender catalogue/save/reopen **59** passed.
  The existing blend-relative session-view warning remains outside this scope.
- Actual mapping and Results dialogues plus the HTML page were captured and
  inspected. The native fixture uses cursor-owned synthetic results, so its
  "Apply to markers" button is disabled as expected.

Evidence: [science checks](table-display/science-checks.json),
[browser checks](table-display/browser-checks.json),
[native checks](table-display/native-checks.json),
[HTML capture](table-display/html.png), [mapping capture](table-display/mapping.png),
[Results capture](table-display/results.png).

All fixtures, FITS files, settings, image registries and browser profiles used
disposable TEMP paths. The system Node was too old for bundled Playwright, so the
bundled Node was used. Initial browser launch needed sandbox approval. The first
GUI capture omitted Blender's event-simulation flag. Its task-owned process was
identified and closed, then rerun with the flag. No user scene, preferences or
supplied FITS were modified. No live network queries, full suite or settled image
benchmarks were repeated.
