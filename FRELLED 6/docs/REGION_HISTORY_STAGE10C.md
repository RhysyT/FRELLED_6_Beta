# Stage 10c — region operation histories, 13 October 2026

Implemented the first of Rhys's final two Stage 10c requests: a permanent,
human-readable parameter record for region map generation and external queries.
This is record-only. No settings restoration, new controls or geometry/transform
tracking were added. Spectral analysis keeps its existing Mbspect records.
Rhys accepted this feature without changes. The preceding Stage 10c controls and
help are also accepted. He will assign the final feature in a new conversation.

## Files and entries

The output directory is `FRELLED 6/Regions`, alongside `FRELLED 6/Mbspect`.
Each region name has at most two JSON histories:

- `<region>_maps.json` for map generation.
- `<region>_queries.json` for external queries.

Files are created on the first applicable operation. Further operations append an
entry to the `history` array, retaining earlier entries. The whole document remains
valid, indented JSON. Entries contain an ISO date/time in `timestamp_utc` (UTC,
with `Z`), the operation's descriptive name, its state and its parameter snapshot.
The file's top-level fields identify the region, category and schema version.

Map settings include the selected map type's relevant controls and the Analysis
FITS path/rest-frequency/coordinate conventions. Enum controls have their stored
value and readable label. Unused contour spacing and single-colour controls are
omitted. Segmentation includes its FITS path. Survey records identify the HiPS
product, band/format and initial appearance. Native survey sampling retains its
existing 4096-pixel maximum. The unused resolution placeholder is not recorded. Axes generation
records its label size, width and colour, but subsequent live axes edits do not log.

Basic queries record providers, source types, redshift options, exclusions, FOV and
units. Browser requests retain the opened URLs and notes. Object imports include
their initial marker appearance. Combined browser/object requests create one entry
per region, containing both. Advanced downloads retain the query specification,
filters, columns/mappings, retrieval budgets and exact builder or expert ADQL.
Manual cached evaluation/update/marker application retain the per-catalogue settings
and duplicate-suppression controls. Generated ADQL/URLs contain their query's spatial
constraint, but region mesh coordinates or transform histories are not copied.

Successful synchronous generation is marked `completed`. Survey jobs and queries
are marked `submitted` when dispatched. These records describe the submitted
parameters, not a claim that a remote service returned successfully. Background
completion does not add another entry. Failed map generation and failed process
launches do not log. Automatic catalogue previews, metadata discovery, result paging,
selection/deletion/visibility and live appearance edits do not create entries.
Cursor-only queries have no region file. Spectral operations are outside this feature.

## Implementation and preservation

`viewer/region_history.py` contains snapshots, JSON append/write handling and a
small map-generation decorator. The decorator covers `maps`, `flux_contours`,
`renzograms`, `isosurfaces`, `segmentation`, `region_axes` and `surveys.start`.
`queries.run` records successful browser dispatch. `query_import.start` records
object imports, accepting browser links for combined requests. `catalogue_queries.launch`
records downloads and explicitly requested cached evaluation/application. Ordinary
automatic preview calls keep the default recording flag off.

Snapshots are taken before map generation or at query submission. They are written
immediately, so later UI changes cannot rewrite them. Appending parses the previous
document, adds an entry, flushes/fsyncs a temporary file and atomically replaces the
history. Temporary files are removed. An in-process lock serialises appenders.
History write errors appear in the console and relevant panel status, without
cancelling a successful map or a launched query. Malformed/unrecognised JSON is
preserved and reported rather than overwritten.

Invalid Windows filename characters/trailing characters are replaced, with a short
name hash preventing sanitisation collisions. Case collisions are separated while
keeping the original name inside JSON. Standard names retain simple filenames.
Histories belong to the name used for the operation. Region rename/delete does not
move or delete earlier records, consistent with not tracking region edits. Regions
with the same name in different viewers share the same named history. Writes occur
in the Blender parent process. Cross-process simultaneous appends from independent
Blender instances are not serialised by the in-process lock.

## Verification

`tools/check_stage10c_history.py` passed **141 assertions** in background Blender
5.2.1. Evidence: [work/stage10c/region-history-2026-10-13](../work/stage10c/region-history-2026-10-13/).
`latest-run.txt` identifies the successful run's fixture directory and sample files.
All test histories were redirected into that evidence directory, leaving the
production Regions folder empty and ready for Rhys's own operations.

The check actually generated ten synchronous map types for two regions using a
small FITS fixture with celestial/spectral WCS, including all scientific maps,
contours, renzograms, surfaces, segmentation and axes. It compared recorded controls
to the settings used and checked operation labels/timestamps, append counts and
unchanged earlier snapshots after editing settings. Survey dispatch, basic browser
queries, object-only/combined imports, builder/expert downloads and cached operations
used deterministic browser/process fixtures, with no remote requests.

It also checked no records from cursor queries, discovery, automatic previews,
region transformations or live appearance changes. It checked two files per region,
safe/distinct names including case collisions, readable indentation, threaded
append preservation, failed map/launch exclusion, malformed-file preservation,
atomic-replacement failure cleanup, continued maps/queries after write failures,
visible warning statuses and viewer unregister/re-register. Eleven changed modules
passed syntax parsing. JSON records were inspected after Blender exited normally.
No new UI was added, so a GUI layout/render check was unnecessary for this feature.

Earlier failed attempts are retained as `attempt1.log`–`attempt3.log`. The first
caught a new snapshot helper assuming StringProperty has `is_array`, corrected with
a guarded attribute lookup. The second used an incorrect operator name in the test.
The third wrongly expected circular ADQL where the existing footprint uses a polygon,
and exited with a live fake worker, causing a shutdown access violation. The final
run cleaned up all jobs and exited normally. No scientific or query algorithms were
changed to satisfy these fixtures. Expected file-write/corruption warnings in the
final log come from deliberate failure tests.
