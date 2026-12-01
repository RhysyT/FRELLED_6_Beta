# Stage 47 — Query feedback, 1 December 2026

Rhys accepts this first user-testing feedback round as complete on 1 December.
Marker-service outage behaviour is supported by offline tests rather than a live
outage observed by Rhys. An updated Windows direct-install ZIP is next in a new
conversation. The preceding
[Stage 46 spectral changes](../stage46-spectral-feedback/README.md), including
the final Manual tooltip and Whole Cube mask exception, are now user-confirmed.

## SDSS release choice

"Survey mirrors" has an "SDSS release" dropdown in the "Catalogues" column,
immediately above "Maximum retries". It offers DR12–DR19, defaulting to DR19.
The choice uses the existing user-wide management settings, independent of saved
projects and of the source-checkbox reset. New Basic query requests record it.
SDSS browser links and their labels use the selected release.

DR17–DR19 use the modern finding-chart route. DR12–DR16 use the older
`en/tools/chart/image.aspx` route, following the legacy finding-chart API.
The [DR19 chart](https://skyserver.sdss.org/dr19/VisualTools/explore/chartinfo),
[DR18 chart](https://skyserver.sdss.org/dr18/VisualTools/explore/chartinfo) and
[DR16 API reference](https://skyserver.sdss.org/dr16/en/help/docs/api.aspx)
were consulted through their official pages. The original legacy route pointed
to the description page and is corrected in the follow-up below. DR19 is the newest SkyServer
finding-chart page verified for this change. SDSS overall has released
[DR20](https://www.sdss.org/science/publications/data-release-publications/),
but its corresponding SkyServer finding-chart route was unavailable to the web
tool, so it is not offered speculatively. This does not establish a permanent
server limitation. The direct image-retrieval endpoint and provider selection
are unchanged, including their existing DR20 SkyServer image-cutout route.

Implementation: `viewer/survey_sources.py`, `survey_mirrors.py`, `queries.py`
and `query_links.py`.

## Partial Basic marker results

The Basic marker worker catches failures separately for each provider and field.
A completed NED or SIMBAD response remains usable when the other provider fails.
An empty successful response counts as available. An interrupted or invalid
provider response does not contribute an incomplete set of paginated rows.

Fields with no available provider are omitted from the scene/cache commit.
Other completed fields still import normally. If no service succeeds anywhere,
the result remains a failure and existing markers are retained. The change does
not alter Advanced query execution or make browser pages depend on marker imports.

For a single unavailable provider, the panel reads, for example:
"Warning : NED unavailable, showing results from SIMBAD only."
The reverse case names NED as the available source. Mixed field failures use the
shorter general warning "Some catalogue queries failed, showing the available
results." Detailed provider errors are printed in Blender's console and retained
in the worker log. Failed-provider details also travel with worker results.

Cached Basic tables record the providers requested, those successfully queried
and their failures. Their main provider label reflects the successful sources,
rather than claiming both sources supplied a result. The request keeps the
original selection. This supports later inspection of an incomplete query.

Implementation: `viewer/query_worker.py`, `query_import.py` and the existing Basic
cache adapter in `catalogue_queries.py`.

## Objects and Redshifts

Switching "Objects" on enables "Redshifts". Its existing callback also enables
"Range". Users can turn "Redshifts" off afterwards, and unrelated changes do not
turn it back on. Switching "Objects" off preserves the user's current redshift
choice. Existing saved settings are not forcibly rewritten during startup.
The affected help sections contain placeholders for Rhys to complete.

## Legacy SDSS route follow-up — 1 December 2026

Rhys confirms the Objects/Redshifts default and working DR18/DR19 charts. His
DR12–DR16 review exposed a wrong link: `chartinfo.aspx` displays the tool's
description inside the sidebar. The correct legacy chart page is `image.aspx`,
as documented in the official DR16 API. The generated links and existing native
checks now use that page. DR17–DR19 retain their modern route.

A live in-app browser check rendered the DR16 sky image at the API's example
position (184.9511, -0.8754 degrees). Its "Explore" link opened the object details
for SDSS J121948.26-005231.6, including imaging and spectral information.
DR17 reproduced Rhys's black error image: its image service could not connect to
its database. DR12's actual image page also returned that server error during
this check. Reaching the description page had previously hidden this separate
service problem. These observations do not establish permanent availability.
[Browser observations](browser-validation.json) retain the URLs and outcomes.

The focused native rerun in S47/r5 passes **46 assertions** with the corrected
routes: [checks](legacy-route-checks.json). The earlier full focused run below
predates this one-line route correction. No claim is made that every offered
release currently has a working remote image service.

## Validation and limits

The final isolated Windows run is `../Beta Release Testing/S47/r4`.
It passes **46 native assertions**, including an actual contained worker and
native marker/cache commits with offline provider fixtures:
[native checks](native-checks.json), [worker result](worker-result.json) and
[cache provenance](catalogue-provenance.json).

The checks cover persisted release selection and generated links for all eight
releases, a Basic query using the selected DR16 page, direct-image independence,
source-reset persistence, Objects/Redshifts overrides, both outage directions,
both services unavailable, a single unavailable selected provider, successful
empty responses, mixed fields, native markers, concise warnings and provenance.
The actual contained worker simulates a NED outage and imports SIMBAD markers.
The opposite result is also committed through the native poll/operator path.
A both-down poll is verified to avoid committing and retain earlier markers.

Focused existing suites also pass:

| Suite | Assertions | Evidence |
| --- | ---: | --- |
| Query links and browser actions | 83 | [JSON](query_links.json) |
| Marker import and coordinate checks | 42 | [JSON](query_import.json) |
| Worker lifecycle and cleanup | 6 | [JSON](query_network_lifecycle.json) |

The total is **177 passing assertions**. The browser-only test now explicitly
turns Redshifts off after testing Objects, and asserts the newly requested
automatic default. These scripts run through `regression_execute.py`, avoiding the
general runner's previously recorded stale inventory audit. This is not a full
regression run and no live NED/SIMBAD outage was induced.

Both final UI captures were visually inspected:
[Survey mirrors](survey-mirrors.png) and [Basic query warning](query-warning.png).
The first native attempt expected a direct URL where the existing browser action
correctly opened a link-index page. R2 corrects the observer and passes 41 native
assertions. R3 adds reverse native import and both-down retention checks. R4
captures the corrected SDSS label and passes the updated existing browser suite.
Earlier attempt artifacts remain in S47/r1–r3.

Preferences, extension resources, temporary files, management settings and image
repository were isolated. The checked expected worker manifest path is 145
characters: [path check](path-check.json). No supplied FITS data, user preferences,
dependencies, durable images or external project assets were modified. No
task-owned Blender process remains. No installer build, push or publication was
requested. The changes are available through the source launcher after restart.
