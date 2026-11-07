# Stage 29 — survey metadata mirrors and colour-row layout

7 November 2026. Mirror and layout changes are implemented for review. Live survey
verification awaits restored connectivity. Rhys deferred fallbacks beyond the
two CDS hosts and will repeat the live tests later.

## Connectivity findings

All built-in survey-image products use CDS MocServer metadata and HiPS2FITS
cutouts. The external SDSS and Legacy browser viewers use separate services.
The [Astroquery HiPS2FITS documentation](https://docs.astropy.org/projects/astroquery/en/stable/hips2fits/hips2fits.html)
documents primary `alasky.cds.unistra.fr` and mirror `alaskybis.cds.unistra.fr`.
CDS also exposes its [MocServer interface on the mirror](https://alaskybis.cds.unistra.fr/MocServer/query).

Tests using the bundled Python outside the sandbox timed out against both CDS
hosts, for metadata and tiny 16 × 16 cutouts. Each HTTPS request timed out at
approximately 12.18 seconds. The same Python successfully fetched the Legacy
viewer (HTTP 200, 0.89 s) and SDSS viewer (HTTP 200, 0.62 s). No proxy was
configured. Older CDS hostname aliases and HTTP also timed out. These are
observations from this machine, not proof of a worldwide outage. No proxy, DNS,
firewall or system settings were changed.

The original bare URL error was consistent with metadata lookup failing: that
path contacted only the primary host. Image cutouts already tried both hosts,
but metadata failure prevented reaching that stage.

## Changes

`viewer/survey_worker.py` now tries primary and mirror MocServer endpoints for
registered dataset identifiers. The ID query, exact-record selection, native
sampling, cache keys and seven-day metadata-cache policy are retained. Explicit
Custom HiPS URLs retain their own `properties` source.

Metadata and cutout errors identify the failing stage and include failures from
both hosts. Cutout validation and cache reuse remain. Worker failure still
prevents commit, retaining existing survey maps. There are no new providers,
stale-metadata fallbacks or additional network services.

`viewer/mapping.py` now gives “Reverse” the final quarter of wide colour rows,
matching the fourth contour-settings column occupied by “Thickness”. The left
three quarters contain a separate “Colour scheme” label and dropdown, avoiding
Blender's truncated embedded property label. Narrow rows retain their heading
above the controls and the preceding 68/32 split. Both scientific-map and
contour/surface branches use this layout. “Invert” is unchanged.

## Validation

**364 assertions passed**: 37 new deterministic mirror checks, 216 colour-control
checks, 47 survey-science checks and 64 survey-Blender checks. The initial mirror
fixture exceeded the Windows path limit for a temporary metadata filename.
Shortening its disposable test token allowed the corrected check to pass.
No production path/storage change was made for that fixture issue.

Mirror checks simulate primary failure for all six built-in survey families in
RGB and single-band modes, then verify mirror success and cached reuse. Coverage
also includes malformed primary JSON, both metadata hosts failing, Custom URLs,
validated RGB/FITS cutout failover, FITS WCS agreement, invalid primary payloads,
cached cutouts with unavailable hosts and errors identifying both hosts. The
maintained check is `stage29_survey_mirrors`.

Native Blender captures at a 20-unit popup width were inspected for integrated
contours and a peak map. Both labels are fully visible. The contour capture places
“Reverse” in the same fourth-column space as “Thickness”. The existing colour
review harness gained optional output/product/width settings, preserving earlier
retained evidence. Configurations were isolated and preference autosaving disabled.

Evidence: [connectivity observations](survey-mirror-evidence/live-observations.json),
[mirror assertions](survey-mirror-evidence/mirrors.json),
[colour checks](survey-mirror-evidence/colours.json),
[survey science](survey-mirror-evidence/survey-science.json),
[survey lifecycle](survey-mirror-evidence/survey-blender.json),
[run summary](survey-mirror-evidence/validation.json),
[contour layout](survey-mirror-evidence/contour-layout.png) and
[map layout](survey-mirror-evidence/map-layout.png).

No successful live CDS download is claimed. The hosts remained unreachable during
diagnosis, so mirror selection was verified with controlled responses. No full
suite, large-scene benchmark or additional fallback was attempted. Disposable
checks used `%TEMP%/FRELLED-stage29-*`. Live testing remains deferred as agreed.
