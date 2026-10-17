# Stage 9 external links - 29 September 2026

## Current behaviour

`viewer/queries.py` provides **Query external databases** below Region mapping. Scene settings preserve NED/SIMBAD/Images/Objects, Classic/Modern, redshift/range filters, object types, FOV/units, image choices and marker appearance. No type is selected by default. **Basic categories**, searchable curated NED/SIMBAD types, exclusive **All objects** and **Clear all** remain available. The earlier apparent Accept success was superseded by a reproducible crash report. The selector now uses `FRELLED_OT_query_types` with native `invoke_props_dialog(..., confirm_text='Accept')`. The former popover/custom confirmation path and no-op Accept operator have been removed. Choices remain stored immediately, including when the dialog is cancelled or dismissed. Rhys subsequently confirmed the replacement no longer crashes. The tooltip describes SIMBAD web and marker-import filtering, and says Modern NED web results are not type-filtered.

Image, NED and type selectors use matching half-width controls. At normal width, **Redshifts**, **Range** and a right-aligned FOV caption share the fields' line. Narrow sidebars use a second FOV row. Enabling **Redshifts** automatically enables **Range**. Classic's tooltip begins "This is unreliable". Saved settings remain respected.

**Run query** uses selected regions, or the 3D cursor if none is selected. FOV zero uses each region's projected XY footprint, or a 3.5 arcmin square at the cursor regardless of selected units. Positive FOV means a square of the specified angular side. Circular services use its enclosing circle. For web queries, multiple regions or unsupported filters open one local index in `work/query-links/`. The index contains one provider/filter/FOV overview, followed by region coordinates, dimensions, enclosing radii, redshift intervals and links. Actual image sizes or window dependence accompany the links. Introductory prose and GALEX history are removed. An **Objects**-only run skips the web index; its import behaviour is documented [separately](QUERY_IMPORT.md).

## Accept crash investigation

The supplied `FRELLED_v6.0.0_dev.crash.txt` reports `EXCEPTION_ACCESS_VIOLATION` in `blender::ui::handle_menus_recursive`, called through the region menu handler. This places the failure in native popup event handling, but does not alone prove the exact memory-lifetime fault. The replacement avoids the old popover closing path rather than changing Blender's binary or manipulating UI memory.

`tools/check_query_accept.py` exercises the actual native dialog in isolated visible Blender with its event simulation API. **Ten keyboard confirmation cycles and ten mouse-click confirmation cycles passed**, alternating saved selections, checking one execution per confirmation and retaining choices. Both sessions exited normally. [Keyboard results](../work/viewer-checks/query-accept/checks.json), [mouse results](../work/viewer-checks/query-accept/mouse-checks.json), [dialog screenshot](../work/viewer-checks/query-accept/native-dialog.png). This is a bounded reproduction check, not proof against every possible session state.

## Catalogue destinations

Modern NED always opens its standard `/conesearch` page. The raw TAP HTML route has been removed following Rhys's formatting report. Redshift availability or a region interval are passed through form parameters. **Selected object types are not applied by this Modern link** and the index says so. Restoring the standard page does not preserve the former TAP preferred-type filter.

Classic NED retains supported OR type constraints. **Galaxies and parts** explicitly excludes QSO/QSO groups unless selected separately. `*` (star or point source) remains allowed pending Rhys's decision. Classic types can be attached to any source name rather than only the preferred classification shown in results. Classic remains unreliable and stopped updates in January 2026.

SIMBAD explicitly requests `output.format=HTML`, `output.file=off` and `output.compressed=off` on both coordinate and criteria links. The old coordinate branch omitted output format and could inherit an ASCII preference. We have not reproduced Rhys's exact browser session, so this is a possible cause, not a confirmed diagnosis. Normal coordinate searches remain available without filters. Type and/or redshift selections use the formatted `sim-sam` criteria page, not TAP/script output.

Basic categories and exact SIMBAD choices are combined into a single `maintype IN (...)` OR clause, then ANDed with the sky circle and optional redshift bounds. `viewer/simbad_types.py` contains explicit primary-code groups checked against [CDS nodes](https://simbad.cds.unistra.fr/guide/otypes/json/otype_nodes.json) and [hierarchy](https://simbad.cds.unistra.fr/guide/otypes/json/otype_links.json) on 29 September 2026. Basic groups include subtype and candidate codes. The native **Galaxy** choice also includes galaxy subtypes/candidates (including Seyfert galaxies), excluding QSO descendants. **Galaxies and parts** excludes quasars and their descendants, but includes Seyferts, groups, clusters and parts. The active-nucleus group overlaps galaxies where scientifically appropriate. Other native selections match only the listed primary classification. **Galaxy** differs from **Galaxies and parts** by excluding the latter's galaxy groups, clusters and part-of-galaxy codes. This avoids admitting objects solely because of a secondary galaxy classification. **Other sources** covers the remaining current primary codes.

No selection or **All objects** means no type filter. NED-specific choices are not translated. The index flags this only when NED types are the only choices, not when a usable SIMBAD type or basic category is also selected. Unknown unsupported choices disable the entire type predicate rather than silently narrowing an OR selection. The resulting query uses at most four criteria (region, primary-type list, lower and upper redshift bounds). Availability uses `redshift > -1`, including zero and negative physical redshifts while excluding missing values. Redshift filtering and type filtering work independently. [SIMBAD criteria documentation](https://simbad.cds.unistra.fr/guide/sim-fsam.htx).

`navigation_coordinates.to_redshift` converts region spectral edges using the existing Analysis rest frequency and convention without observer-frame correction. Conversion failure cancels instead of issuing an unbounded range search. Cursor queries have no spectral region: they request availability and explicitly report that Range was not applied. Survey images do not use catalogue filters.

## Images

Nine choices remain: SDSS, Legacy Survey, GALEX, Pan-STARRS, DSS2, DSS2 colour, 2MASS, 2MASS colour and Custom HiPS. Rhys confirms GALEX FOV and the colour destinations work correctly. Their URL behaviour is unchanged in this correction.

SDSS supplies pixel width/height and scale. Pan-STARRS supplies an enclosing square. IRSA DSS2/2MASS use `locstr`, `reproject=true` and square `subsetsize`; the earlier bounded redirect retained the exact target. The earlier individual 2MASS Atlas-tile offset is not independently confirmed resolved. The accepted colour HiPS link is a centred alternative. Aladin horizontal FOV is max(requested width, 2.5 times requested height). Visible height depends on browser shape. MAST's 6000-pixel and IRSA's 60-arcmin limits fall back to Aladin. Tiny IRSA requests grow to its 0.1-arcmin minimum.

## VCC 2070 / NGC 4698 regression

Rhys found that SIMBAD's object-ID page contained this galaxy while the regional Galaxy query omitted it even without a redshift requirement. The ID page confirms preferred type **Sy2**, radial velocity 1009 km/s and z=0.003371. The previous exact `maintype IN ('G')` query excluded that primary subtype. The Galaxy expansion fixes this while retaining primary-type matching and excluding quasars.

`tools/check_simbad_ngc4698.py` passed three small live queries at 12:48:22.91, +08:29:14.67 using a 3 arcmin square's enclosing circle. NGC 4698 appeared in formatted HTML without redshift filtering, with availability, and with z between 0.0033 and 0.00345. The original region's spectral width was not supplied, so its precise interval was not reconstructed. Mixed NED:G + SIMBAD:G has no unsupported-NED warning. [Live results](../work/viewer-checks/simbad-ngc4698/checks.json).

## Checks and remaining review

- `tools/check_query_links.py`: **81** bounded Blender geometry/science/URL/operator/index checks, including rotated WCS, RA wrap, cursor fallback, Classic exclusions, standard NED URL, SIMBAD redshift predicates and a real M33 spectral interval. [Results](../work/viewer-checks/query-links/checks.json).
- `tools/check_queries_gui.py`: **20** background GUI/settings checks and **three** save/reopen checks.
- `tools/check_query_destinations_refinement.py`: standard NED and two bounded SIMBAD requests returned HTTP 200. Saved SIMBAD HTML contains actual results, including M33 at z=-0.000598, and the requested criteria. [Live results](../work/viewer-checks/query-links/live-refinement.json). NED HTTP success alone is not a browser visual review.
- `tools/check_simbad_web.py`: six small M33 requests used a private cookie jar, with an ASCII control followed by five formatted HTML searches. Verified coordinate HTML, galaxy+range, exact native type, OR selection and type filtering without redshift. The galaxy-range match was M33, and GiG OR Star gave six matches. [Results and URLs](../work/viewer-checks/simbad-web/checks.json). The browser's styled sortable table, object links and redshift column were visually inspected.
- Rhys confirms the replacement Accept dialog no longer crashes, and accepts NED results. NED behaviour was not changed for the SIMBAD work.

**Subsequent import work:** Catalogue names and native type metadata are now retained on internal markers, with filters applied to NED/SIMBAD TAP tables. Importing, deletion and visibility are described in [QUERY_IMPORT.md](QUERY_IMPORT.md). This report remains the record for the accepted browser links. A custom formatted web results page remains deferred.
