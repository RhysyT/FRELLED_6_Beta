# HTML catalogue refinement — 6 October 2026

Implementation: `viewer/catalogue_html.py` generates the snapshot and embeds download bytes. `viewer/catalogue_html.html` is the authoritative presentation template. Reopen FRELLED and generate a new HTML result to see these changes. Existing snapshots are not rewritten.

- All matched table rows appear by default. Optional pages contain 25, 50, 100 or 250 rows. Search and sort retain their previous semantics.
- Headers set minimum widths from their complete labels. Right-edge handles support pointer dragging and keyboard arrows. Width choices survive searching, paging and column toggles during the session.
- Horizontal scrollbars above and below the table synchronize, including after column changes. The hint is immediately below the row controls and reads "Click at the edge of each column header to adjust its width." (Rhys's final cosmetic revision).
- The collapsed "Columns and definitions" section is above search/sort. Each downloaded column has a visibility checkbox beside its unit and definition. "All" supports mixed selection. Initial display choices still come from FRELLED.
- The shared native description cleaner removes leading CDS missing-value/note markers while retaining genuine "[?]" text. Raw metadata is retained in the data files.
- Marker-hiding columns, row shading and counts are removed from the HTML presentation. Table rows continue to include nearby objects whose markers are hidden.
- "Search this table" and "Save CSV file" use the requested wording. VizieR snapshots include "Open original VizieR table" using the existing service URL builder.
- CSV and filtered/original VOTables are embedded as base64 bytes and downloaded through Blob URLs. VOTables are XML data files, not formatted HTML reports. The original cached VOTable bytes are retained when available. Standalone callers without that cache get a serialization of the original input table.
- "Save HTML page" uses the browser save picker where available, otherwise a normal HTML download whose location follows browser settings. The saved page embeds its data, scripts and download files. Reopening starts with the original snapshot display choices. Embedding increases file size, and all-row rendering at the maximum catalogue budget has not been benchmarked.

## Verification

`check_catalogue_core.py`: 86 checks passed. Its obsolete marker-representative HTML assertion was replaced by an assertion that marker-hiding presentation is absent.

`check_catalogue_html.py`: 10 export-integrity checks passed on a 71-row offline fixture. Embedded CSV and both VOTables match the generated files byte for byte. Checks cover row count, cleaned descriptions, genuine "[?]", safe HTML escaping, template-token preservation, the VizieR link and exact large integer IDs. Astropy emits an expected XML-ID normalization warning for the deliberately long heading.

In-app Chromium inspection confirmed 71 default rows, all headings fitting their cells, 25-row paging with 21 rows on the last page, search resetting paging, one-result and zero-result searches, All off/on yielding two/eight headers, and a keyboard resize from 120 to 140 pixels. Top/bottom scroll positions both reached 20 pixels. The default narrow-window screenshot was inspected and saved as [default.png](../work/viewer-checks/advanced-catalogues/html-polish/default.png).

The browser eventually reported "HTML page saved." after the save-picker action. Rhys confirmed saving the fixture to his Desktop. Static inspection of that copy verified 71 rows, three intact embedded downloads, an empty sort control ready for initialization, and no external script/style dependencies. The browser tool blocks file:// navigation, so visual reopening remains unverified. The VOTable download event timed out in the in-app browser without a console error. OS-level CSV/VOTable delivery, pointer dragging and other browsers remain unverified. No Blender execution, live service requests or marker changes were needed. Rhys accepted the HTML refinements and explicitly declared stage 9 complete on 6 October 2026. The bounded validation limits above remain recorded.
