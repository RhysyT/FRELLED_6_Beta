# Navigation name-resolution service review — 6 November 2026

This is the original investigation. The first two recommendations and query-panel
mirror support were subsequently authorised and implemented. See
[implementation and validation](SIMBAD_MIRRORS.md). Independent NED lookup remains
on hold.

Rhys reported failures resolving M33, M101 and VCC2000, while M31 returned sky
coordinates slowly without velocity. He requested investigation and consideration
of alternate services. This review made no production-code or preference changes.
It did not change which navigation messages enter the console log.

## Reproduction and cause

The maintained external resolver reproduced all four observations with network
access outside the sandbox:

| Name | Current resolver | Elapsed |
| --- | --- | --- |
| M33 | Failure, primary request timed out | 36.41 s |
| M101 | Failure, primary request timed out | 36.41 s |
| VCC2000 | Failure, primary request timed out | 36.41 s |
| M31 | Sesame position, no redshift | 26.53 s |

`viewer/resolve_source.py` requests the Strasbourg SIMBAD script endpoint with a
15-second timeout. Any exception, including a parse/not-found error, takes the
same fallback path. Astropy `SkyCoord.from_name(..., cache=False)` then tries its
two configured Sesame URLs with a 10-second timeout: Strasbourg first, then
Harvard. These serial waits explain the observed timing. The process has a
separate 45-second UI watchdog in `navigation.poll_lookup()`.

Bounded direct requests confirmed timeouts at the Strasbourg SIMBAD endpoint,
Strasbourg Sesame and the Strasbourg VizieR Sesame endpoint from this machine.
This establishes the current connectivity/service failure along this route,
not a globally confirmed outage. SIMBAD and Sesame are not independent
institutions: CDS operates SIMBAD, and its Sesame resolver queries SIMBAD, NED
and VizieR. See [Sesame documentation](https://vizier.cds.unistra.fr/vizier/doc/sesame.htx).

Harvard's Sesame endpoint answered M31 in 0.57 s and explicitly identified its
answer as cached. It returned RA/Dec and a `%V` record containing velocity
`-300.0` km/s and redshift `-1E-03`. Harvard's M33 requests timed out, including
the XML endpoint. The difference is therefore compatible with a cached M31
answer remaining accessible while other queries cannot complete. The test does
not establish how the server internally handles those uncached requests.

The FRELLED fallback uses Astropy's sky-coordinate-only interface, then explicitly
returns `redshift=None`. It never reads velocity/redshift, even if Sesame returns
them. M31's missing velocity here is therefore a fallback limitation, rather
than evidence that the catalogue lacks a value. The worker's explanatory `note`
is also not displayed by `navigation._apply_lookup()`.

The generic failure text retains only the primary SIMBAD exception and discards
the Sesame exception details. It conflates unreachable services, parse errors
and genuine object-not-found results. The successful sky-only status says the
spectral coordinate was not found, without explaining that this fallback does
not extract one.

## Working endpoints and scientific behaviour

The identical SIMBAD script, parsed by the existing `parse_simbad()`, succeeded
for every name at the [official Harvard mirror](https://simbad.cfa.harvard.edu/simbad/):

| Name | RA / Dec, ICRS degrees | Redshift | Elapsed |
| --- | --- | --- | --- |
| M33 | 23.4620690622 / 30.6601751120 | -0.000598 | 0.49 s |
| M101 | 210.802429 / 54.348750 | 0.000811 | 0.45 s |
| VCC2000 | 191.1332558422 / 11.1904830853 | 0.003623 | 0.43 s |
| M31 | 10.684708 / 41.268750 | -0.001 | 0.49 s |

This supports a service/route problem plus limited fallback handling. It does
not indicate a regression in name parsing or rejection of negative redshifts.

NED's current `NED::API/OverviewOfObject` also returned positions and redshifts
for M33 and VCC2000 in 3.49 s and 2.94 s. NED returned approximately
`-0.0005976801` and `0.003612` respectively. These adopted values differ slightly
from SIMBAD, so a provider fallback should retain clear provenance. NED's
documented equatorial coordinates are FK5 J2000, while the current SIMBAD result
is ICRS. A new provider needs the appropriate frame conversion, not just relabelled
coordinates. See the [current NED API specification](https://ned.ipac.caltech.edu/Docs::API/).
NED now marks its legacy API deprecated, with data ingestion limited after
January 2026. A legacy CGI request was probed successfully here but is not the
recommended integration route.

## Recommended next change, awaiting authorisation

1. Add automatic Harvard SIMBAD failover and bounded/shared waiting, so a dead
   Strasbourg endpoint does not force the current 15-second wait before any
   complete alternate answer is considered. This preserves the same database,
   script format and existing redshift conversion path.
2. Distinguish service timeouts, lookup-not-found and successful partial answers.
   Include the answering endpoint and explain missing spectral extraction
   accurately. Keep ordinary navigation feedback in the panel, consistent with
   Rhys's preference, rather than expanding console logging during this review.
3. Consider the current NED API as a genuinely independent extragalactic fallback.
   It is feasible and was live-tested, but requires coordinate-frame conversion,
   redshift/null/ambiguity handling and provider provenance. The working SIMBAD
   mirror is the smaller first change. Sesame could also expose its returned
   spectral values if its format and conventions are handled explicitly.

Retained evidence: [endpoint probes](NAVIGATION_SERVICE_ENDPOINTS.json),
[parsed mirror and NED results](NAVIGATION_SERVICE_ALTERNATIVES.json), and
[M31 Sesame response](navigation-sesame-m31.txt). Full response bodies and probe
scripts remain in the named temporary folder
`FRELLED-name-service-check-37fd0577`. The initial sandbox request was refused;
the reported network results used approved outside-sandbox access. No Blender
GUI, FITS science or full regression checks were needed for this assessment.
