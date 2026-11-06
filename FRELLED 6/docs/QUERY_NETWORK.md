# NED timeout and interrupted-connection fixes — 30 September 2026

**6 November 2026:** SIMBAD basic/advanced queries now select a responsive
Strasbourg/Harvard endpoint and pin paged results and asynchronous jobs to that
server. NED transport is unchanged. See
[mirror implementation and checks](../../docs/phase5-developer-tools/stage27/SIMBAD_MIRRORS.md).

## Diagnosis from the reported runs

The original log at `work/query-imports/71cd331d68de44f1a1bb695eefc9f7eb` reports **1,000 retrieved / 238 retained**, followed by `The read operation timed out`. The traceback places the timeout while waiting for the HTTP response to the next TAP page. The first 238 rows were pending results, not yet Blender objects. The importer still needed to retrieve the remaining pages to establish a complete result and enforce the retained-object allowance. The original request used an enclosing cone followed by exact local spatial clipping.

The screenshot's no-region-selected run is `8daebed0a25248fb94c59b06f67bf450`. Its traceback shows `SSL: UNEXPECTED_EOF_WHILE_READING` during `urlopen`, before the cursor query returned a table. This is an interrupted HTTPS connection. There is no evidence that a downloaded catalogue was corrupted. Original requests/results/logs were preserved.

## Changes

- `viewer/query_transport.py` retries transient HTTPS EOF, connection resets, timeouts, incomplete Content-Length responses and temporary HTTP errors up to three attempts with short backoff. Invalid queries and certificate verification errors are not retried. Responses remain bounded, and SSL verification remains enabled.
- NED searches with an enclosing radius of at least one degree automatically use asynchronous TAP for each page. The server executes for up to ten minutes per job, with a twelve-minute polling deadline. Short control/download requests retain a 60-second socket timeout. Small NED and SIMBAD requests retain synchronous TAP with retries. The retained 1,000-object allowance and ID paging are unchanged.
- Worker status explicitly identifies the page being requested and how many objects are retained from completed pages. Async phase polling keeps progress current while NED executes the query.
- `query_import.py` stops a worker after four minutes without new progress, instead of imposing the former whole-query wall-clock timeout. It checks completed results before the watchdog, also correcting a latent bug where a finished worker could be rejected after Blender had been busy for more than four minutes. This extra fix was encountered within the requested timeout work.
- Completed or failed async jobs are deleted. Cancellation kills the contained local worker and starts a separate contained cleanup helper. NED's gateway rejected HTTP DELETE with 403, so cleanup uses the supported UWS POST `ACTION=DELETE` form. The redirected job-list response is closed without downloading its potentially large body. Cleanup is bounded and best effort. Closing Blender can interrupt cleanup, and an unacknowledged submission may lack a job ID, so the server execution limit also bounds leftover work.
- Failed/incomplete catalogue queries retain earlier imports. Successfully downloaded pages stay pending until the whole result has been checked. No partial import is presented as complete.

## Validation

- `tools/check_query_network.py`: **13 deterministic checks passed** for EOF retry, truncated-response retry, bounded timeouts, certificate/HTTP-400 handling, HTTP-503 retry, async completion/error/deadline cleanup, job URL constraints, large/small NED routing and explicit continuation progress. `work/viewer-checks/query-network/checks.json`.
- `tools/check_query_network_lifecycle.py`: **six background Blender checks passed** for completed results beyond the former deadline, async progress renewing the watchdog, stale-worker termination, cancellation, contained cleanup and helper closure. Its first fixture run shared a temporary state file with the concurrent live replay; the fixture was isolated before the passing rerun. `query-network/lifecycle.json`.
- `tools/check_query_network_live.py`: replayed the exact two reported requests without adding Blender objects. Cursor: **0 matches, complete in 1.314 seconds**. Large region: **1,092 rows retrieved / 259 retained, complete in 104.9 seconds**. The large replay passed the original first-page 238-row point and completed the second page. Its first run still logged HTTP-403 cleanup errors; the POST cleanup fix followed. `query-network/live-replay.json`.
- `tools/check_query_network_async_blender.py`: the final transport imported NGC 4698 through the external async worker in a small synthetic scene (**7.418 seconds**). A second job was cancelled, existing markers were retained, the cleanup helper finished, and a subsequent GET returned **404**, confirming remote deletion. `query-network/async-blender.json`.
- Existing **17 footprint/filter**, **41 marker**, and **82 external-link checks passed** after the fixes. GUI controls were not changed. No interactive review or service-uptime guarantee.

[NED's TAP guide](https://ned.ipac.caltech.edu/Documents/Guides/Interface/TAP) recommends asynchronous requests for large searches. Timings are individual live checks, not benchmarks.
