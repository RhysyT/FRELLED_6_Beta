# Stage 31 — independent survey-image backups

10 November 2026. Implements the [accepted handoff](SURVEY_BACKUPS_HANDOFF.md).
Stage 31 and Phase 5 remain open for Rhys's review and remaining cleanup.
The [11 November resolution/colour follow-up](SURVEY_RESOLUTION_AND_COLOUR.md)
supersedes this report's initial size refusals and DSS2/SDSS RGB routing.

## Retrieval and scientific contract

`FRELLED 6/viewer/survey_worker.py` retains both CDS metadata/cutout hosts first.
After metadata or cutout failure, `survey_backups.py` uses numeric ICRS coordinates
and local product knowledge. No backup depends on CDS metadata or name resolution.
Catalogue-query code and help wording are unchanged.

| Survey | First independent backup | Additional eligible route |
| --- | --- | --- |
| Legacy DR10 | Legacy Surveys viewer | None |
| GALEX | Legacy Surveys viewer | None |
| Pan-STARRS | STScI PS1 public stacks | Legacy viewer for RGB and g/r/i only |
| SDSS | NASA SkyView | Legacy viewer for RGB and g/r/i only |
| DSS2 | NASA SkyView | None |
| 2MASS | NASA SkyView | None |
| Custom HiPS | None established | None |

RGB comes from a provider's JPEG/composite endpoint. Scalar companions establish
WCS, bands and coverage only. FRELLED does not assemble bands into RGB or derive
colour channels. STScI supplies i/r/g RGB. SkyView supplies i/r/g SDSS,
IR/Red/Blue DSS2 or K/H/J 2MASS RGB. Legacy supplies its default composite.
Unavailable RGB fails, even if scalar companions are available. Individual bands
remain individual bands. Legacy FITS BANDS/BANDn, STScI filter headers and every
SkyView FITS companion's survey HISTORY are checked before use.

The existing `survey_science.grid` remains authoritative. Successful CDS metadata
retains its native/hierarchy sampling floor. When metadata fails, the built-in
native sampling is used. Neither target dimensions nor footprint are replaced by
the provider's cutout geometry. A north-up ICRS TAN envelope encloses sampled
target boundaries and interior, including a margin for interpolation and centre
rounding. Returned FITS geometry is checked against requests. STScI instead uses
its returned native skycell WCS with centre/scale checks. Astropy transforms frames
and SciPy performs bilinear geometric resampling in bounded row blocks. RGB is
flipped between provider image rows, FITS pixel rows and the output PNG as required
by the existing Blender UV convention. Provider RGB channels receive the same
coordinate transform, with no colour recipe or intensity scaling added locally.

Invalid support remains NaN for scalar maps or transparent for RGB maps. At least
one target pixel must have usable support. Partial coverage is recorded, without
interpolating across blank pixels. Legacy zero-fills missing areas, so the adapter
conservatively excludes pixels where all requested companion bands are zero.
This can also exclude genuinely zero-valued support. These are display maps,
and the provider/reprojection processing remains explicit in provenance.

## Limits, cache and lifecycle

These are single-cutout adapters, without mosaicking. Conservative envelope-side
limits are 512 for Legacy (its documentation/source disagree about larger sizes),
6000 native pixels for STScI, and 4096 for this SkyView adapter. These limits do
not resize or crop the target. Oversized requests fail normally. Footprints more
than five degrees from their centre are also refused. The original target safety
limit still applies. Full-size service limits have not been live-tested.

Cache files remain in the declared project's `Assets/Surveys/`. Backup filenames
use a `backup-` prefix and a digest of provider, release/layer, selected band or
external RGB product, processing/version and exact target grid. JSON companions
retain request URLs, returned WCS, coverage and provenance. Products publish only
after validation. Cache reuse revalidates type, dimensions, WCS and coverage.
Missing/corrupt coverage is downloaded again. Existing CDS version-1 cache keys
are unchanged, and backups cannot overwrite those identities. No central storage
or project-save ownership code was changed.

The existing contained sequential worker, cancellation, source/region checks and
staged Blender transaction are reused. A later region failure returns no partial
result list. Completed cache entries may remain reusable, but previous maps stay
in place. Successful commits report the actual provider or provider cache. An
actual fallback starts “CDS image query failed. Attempting backup sources...”.
Final all-source failure says “Survey image query failed. Please try again later.”
Technical CDS and backup diagnostics reach the existing console, Blender controls
and optional log once each.

## Validation

Retained evidence is in [backup-checks](backup-checks/):

- [185 deterministic assertions](backup-checks/offline.json) from
  `tools/check_stage31_survey_backups.py`: every built-in band and RGB mode,
  both metadata/cutout outages, eligible provider-to-provider fallback, missing
  bands, absent/grayscale RGB, malformed dimensions/WCS, empty/partial coverage,
  cache separation/reuse/repair, size refusal and incomplete multi-region failure.
  Analytic asymmetric scalar and RGB fixtures verify orientation and alignment
  for ordinary, rotated, sheared, Galactic and RA-wrap WCS, including boundaries.
- [23 focused Blender assertions](backup-checks/blender.json) from
  `tools/check_stage31_survey_backups_blender.py`: actual contained workers with
  all network disabled, project-owned backup cache commits, packed pixels,
  PNG orientation, provider labels, cancellation and terminated processes,
  source/region changes, staging rollback, all-source failure and save/reopen.
  [Native GUI evidence](backup-checks/gui.json) repeats these checks. Inspected
  [progress](backup-checks/progress.png), [success](backup-checks/success.png) and
  [failure](backup-checks/failure.png) use staged production status strings in the
  actual sidebar. These captures establish layout, not live download timing.
- Existing [24 message checks](backup-checks/messages.json),
  [37 mirror checks](backup-checks/mirrors.json),
  [47 science checks](backup-checks/science.json) and
  [64 Blender lifecycle/render checks](backup-checks/surveys-blender.json).
  The message fixture now includes the real backup attempt/failure diagnostic.
- [Five bounded live adapter successes](backup-checks/live.json) near NGC 2903:
  Legacy g scalar, GALEX RGB, STScI PS1 RGB, SkyView DSS2 Blue scalar and SkyView
  2MASS RGB. [One further 2MASS RGB check](backup-checks/live-skyview.json) checks
  every companion's survey identity after that validation was tightened. These
  do not establish all-band/whole-survey coverage or successful live CDS fallback.

Python parsing and scoped whitespace checks passed. No full suite, catalogue
queries, supplied FITS, protected sources, help or Roadmap edits were undertaken.
Wide mosaics, actual coverage edges, large-image workloads, all live bands and
survey animation export remain untested. GUI shutdown retained Blender's small
native allocation diagnostic (679 bytes), without a draw exception in the final run.

Early test harness corrections addressed fixture sampling, Blender axis order,
pixel caps, cache availability and window lookup after reopen. One early save test
omitted registry isolation and inserted its TEMP viewer into the normal registry.
The exact entry was verified to have zero dependencies and removed alone. No
image/dependency records or normal management preferences were changed. Subsequent
checks use isolated TEMP settings, image registry, projects and Blender config.

Official interface references: [Legacy cutout URLs](https://www.legacysurvey.org/viewer/urls),
[Legacy geometry/source](https://github.com/legacysurvey/imagine/blob/main/map/views.py),
[STScI PS1 example and row orientation](https://ps1images.stsci.edu/ps1image.html),
[STScI service and size/padding](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812251/PS1%2BImage%2BCutout%2BService),
and [SkyView external RGB output/companions](https://skyview.gsfc.nasa.gov/current/docs/batchpage.html).
