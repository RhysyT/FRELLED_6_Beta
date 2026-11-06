# SIMBAD mirrors and navigation feedback — 6 November 2026

Rhys authorised mirror failover and clearer navigation feedback from the
[service assessment](NAVIGATION_SERVICE_REVIEW.md), plus basic/advanced query
mirror support. Independent NED lookup remains on hold. No NED endpoint, query
predicate, redshift convention or spatial filter was changed. Rhys subsequently
confirmed correct behaviour in navigation and queries and accepted this work.
NED mirror support and independent NED name lookup are deferred unless needed
later. Stage 27's final completion will be scoped in a new conversation.

## Implementation

`viewer/simbad_service.py` shares the Strasbourg and Harvard HTTPS roots,
labels, routing and bounded read-only races. Native reader threads are daemons,
so successful answers do not wait for a failed peer during worker process exit.

`resolve_source.py` sends the existing name query to both SIMBAD sites under a
shared five-second deadline. The first valid position/redshift answer wins and
identifies the site. Negative/zero redshifts keep their existing treatment.
If neither succeeds, the retained Sesame fallback tries its two sites with a
second shared five-second deadline, including names absent from SIMBAD. No
independent NED client was added. The UI's existing 45-second process watchdog
remains a final backstop around the shorter network stages.

The sky-only fallback now explains that it does not extract velocity/redshift,
rather than claiming the catalogue lacks them. Worker notes appear in Navigation.
Complete not-found results are distinguished from service failures. Other errors
retain per-site reasons for both SIMBAD and Sesame. Existing fields survive
failure and partial answers retain the spectral field. Routine feedback remains
in the panel, without adding console log output.

Basic browser searches race TAP availability endpoints on a background thread,
then update their original link index and open the chosen site on Blender's main
thread. Choices are cached in memory for two minutes, never in preferences or
projects. NED-only browsing stays immediate even during a SIMBAD check. Indexes
retain an alternate-site link. Both-site failure opens an index with both URLs
and the failure details. File loading/unregistration cancels stale browser opening.

Basic imports and advanced synchronous metadata requests use the selected TAP
endpoint. A transient first-page synchronous failure can switch mirrors. After
receiving the first page, a basic paged result pins its server for the whole
field. A later failure aborts the transaction and asks for retry, preserving
existing objects. This avoids mixing potentially different mirror snapshots.
Invalid ADQL, size limits and scientific parsing errors do not trigger replay.

Advanced asynchronous jobs choose a server before their single creation request.
Harvard job URLs remain on Harvard for polling, retrieval and deletion. Trusted
URL validation accepts both configured sites and known aliases while rejecting
foreign hosts, credentials, nonstandard ports and invalid path/query additions.
The extension also fixes a pre-existing edge case accepting `.` or `..` as job IDs.
An ambiguous submission failure is not replayed, since a job may already exist.

New basic/advanced manifests retain `simbad_root` for source/object links.
Advanced HTML includes it in provenance. Harvard's object-type guide needs
`/simbad/guide/otypes.htx`: the Strasbourg-style `/guide/otypes.htx` returned 403.

## Validation

- [34 deterministic assertions](SIMBAD_MIRROR_CHECKS.json): races/deadlines,
  slow-peer exit, unknown names versus outages, retained Sesame-only names,
  partial feedback, URL trust, page pinning, no unsafe async replay, and links.
- [16 live assertions](SIMBAD_MIRROR_LIVE.json): all four named galaxies with
  redshifts, a tiny basic field, filtered/unfiltered browser pages, mirror guide,
  advanced metadata and one small asynchronous job. Deletion was independently
  confirmed by a missing-job response. M33/M101/VCC2000/M31 resolved via Harvard
  in 0.35–0.53 seconds in the retained run.
- [31 Blender assertions](SIMBAD_MIRROR_BLENDER.json): real lookup subprocesses,
  native spectral conversion, cursor/field preservation, no routine navigation
  log output, browser routing/index updates, failure, cancellation, NED-only
  independence and unregister cleanup.
- [Native GUI result](SIMBAD_MIRROR_GUI.json): actual lookup and browser-selection
  callbacks. The inspected [screenshot](simbad-navigation.png) shows M33 optical
  velocity near `-179.275894 km/s` and wrapped Harvard provider feedback.
- [Maintained scoped regression run](SIMBAD_MIRROR_REGRESSION.json): six entries,
  254 assertions. Query network 13, catalogue transport 46, rectangular filtering
  17, basic import 42, query links 82, navigation 54. Full suite not run.
  [Individual assertion results](SIMBAD_MIRROR_REGRESSION_CHECKS.json) are retained.

Checks used isolated configurations, disabled preference autosaving and disposable
outputs. M33 FITS was read only. The master blend, user viewers and their logs
were not saved or changed. Browser launching was intercepted in the GUI tests;
the two actual web-query pages were fetched directly in the live tests.

Tests caught duplicate browser-timer registration during manually polled repeated
selections, a repeated worker-fixture directory collision, new alternate-link
count expectations, and the differing guide path. These were corrected before
retaining successful results. Old transport tests now mock server selection and
old link tests wait for asynchronous opening.

The standard runner initially stopped because seven recent manual tools lacked
inventory records. They are now classified as manual validation, without adding
live/GUI work to automatic profiles. The audit covers 413 current scripts,
preserving all 293 baseline records and 142 scheduled entries. This incidental
bookkeeping correction restored the scoped runner.

Availability can change after selection and the cached choice can be two minutes
old. Running asynchronous jobs are never migrated. These small checks do not
establish heavy-download throughput, global uptime or mirror synchronisation lag.
Sesame spectral extraction and independent NED name lookup remain outside scope.
