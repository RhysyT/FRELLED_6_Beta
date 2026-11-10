# Stage 31 — independent survey-image services and simpler CDS messages

10 November 2026. Rhys accepted the three-service recommendation and confirmed
the simplified messages. The [implementation handoff](SURVEY_BACKUPS_HANDOFF.md)
records his additional rule: retrieve externally supplied RGB images only, with
no local RGB generation or invented colour recipes. Missing RGB may fail. That
decision supersedes assembly suggestions in the initial research below. Catalogue
query changes remain outside scope. The [implementation report](SURVEY_BACKUPS_IMPLEMENTATION.md)
now records the adapters and their checks. The initial research and pre-adapter
message work below remain historical evidence.

## Dependency and supported products before backup implementation

All built-in survey maps use CDS MocServer metadata and CDS HiPS2FITS, trying
`alasky` and then `alaskybis`. An outage of metadata prevents image requests too.
Custom URL metadata comes from that URL's properties file, but its cutout still
uses CDS. Loaded maps remain available. Regenerating from a cached cutout still
requires usable metadata, whose local cache expires after seven days.
The reported prolonged CDS outage
was not diagnosed again here. The earlier
[mirror investigation](../stage29/SURVEY_MIRRORS_AND_LAYOUT.md) retains its network
observations, rather than establishing today's global service status.

Current choices: SDSS u/g/r/i/z, Legacy DR10 g/r/i/z, GALEX FUV/NUV, Pan-STARRS
g/r/i/z/y, DSS2 Blue/Red/NIR and 2MASS J/H/Ks, each also with an RGB choice.
Custom HiPS is a seventh, unconstrained family.

## Coverage and live observations

The table describes useful independent candidates, not changes to FRELLED's
available surveys. All live samples used numeric coordinates near NGC 2903
(RA 143.042°, Dec 21.5°), without invoking a CDS name resolver. One position
cannot establish a service's reliability or coverage over a whole survey.

| FRELLED survey | NASA SkyView | Legacy viewer cutouts | STScI Pan-STARRS service |
| --- | --- | --- | --- |
| SDSS | Documented u/g/r/i/z. g FITS returned valid data. RGB can be assembled through SkyView's RGB interface. | Valid RGB and g/r/i cube returned. **No u/z** in this viewer's SDSS layer. | Not an image provider for SDSS. |
| Legacy DR10 | No independent native Legacy route established in this investigation. | Valid RGB and g/r/i/z FITS cube returned. Preferred candidate. | No. |
| GALEX | FUV/NUV documented. NUV FITS returned valid data. RGB needs an explicit two-band colour recipe. | Valid RGB and NUV/FUV FITS cube returned. Convenient ready-made colour composite. | No. |
| Pan-STARRS | No independent native route established. | Valid RGB and g/r/i cube returned. **No z/y** in the tested layer. | Lists all g/r/i/z/y stacks. Valid g FITS and i/r/g RGB returned. Preferred full-band candidate. |
| DSS2 | Blue/Red/IR documented. Valid Red FITS and IR/Red/Blue RGB returned. | No DSS2 route established. | No. |
| 2MASS | J/H/K documented. J FITS returned valid data. K/H/J is a viable three-band RGB request. | A layer exists in the public source, but both tested RGB/FITS requests returned HTTP 500. Do not depend on it. | No. |
| Custom HiPS | No general equivalent guaranteed. | No general equivalent. | No general equivalent. |

There were **15 validated cutout payloads**: eight Legacy RGB/FITS responses
across its own, SDSS, GALEX and PS1 layers, two STScI cutouts and five SkyView
products. Scalar arrays had finite, nonconstant data. Six colour payloads decoded
as RGB. The other successful requests retrieved a PS1 file list, a SkyView RGB
output identifier and the provider's documentation/source. Legacy 2MASS returned
HTTP 500 twice. The initial sandboxed probes were refused locally and are not
evidence of remote service failures. The unrestricted probes are retained in
[observations](survey-message-checks/live-observations.json) and
[payload inspection](survey-message-checks/payload-inspection.json).

Two important empirical details:

- Legacy returned `BANDS=gri` for both an SDSS request with `bands=ugriz` and a
  PS1 request with `bands=grizy`. HTTP 200 is insufficient. A future adapter must
  check the actual band identifiers, not just plane count or response format.
- Small Legacy/SkyView RGB samples were 32×24. PS1 samples were 32×32. The native
  PS1 cutout shape/skycell boundary behaviour differs from the present exact-grid
  CDS API, so byte retrieval alone does not finish the integration.

## Retrieval complexity and recommended decision

**A mixture of three providers should cover all six built-in survey families**:
Legacy for its own DR10 and GALEX, STScI for Pan-STARRS, and SkyView for SDSS,
DSS2 and 2MASS. This is a recommendation based on documented coverage and the
sample downloads, not a completed integration or complete live band matrix.
Legacy's SDSS/PS1 RGB and g/r/i products could provide additional fallbacks later.

- Legacy is the simplest request interface: a JPEG or FITS URL with position,
  width/height, pixel scale, layer and bands. Multi-band FITS arrives as a cube.
  Its published DR10 page says a 512-pixel maximum, whereas the public server
  source clamps at 3000. Only small images were tested. Larger requests need
  verified limits and shape checks rather than an assumption of FRELLED's 4096.
- SkyView accepts numeric position, survey, projection, image size and sampling.
  Single-band FITS is straightforward. Its RGB batch interface first returns a
  generated output identifier, followed by retrieval of the colour JPEG. The
  DSS2 composite was actually fetched and decoded in this investigation.
- STScI needs a file-list query followed by a FITS or colour cutout query. RGB
  explicitly selects separate red/green/blue files. Small cutouts are simple,
  but larger regions may cross skycells and need mosaicking. Its documentation
  describes a 6000-pixel cutout limit and blank padding outside the source image.
  This is a Pan-STARRS image service. Other survey overlays in its viewer are
  catalogues, not alternative background-image datasets.

The shared integration work is more substantial than substituting URLs, but
should remain in retrieval/preparation code:

1. Resolve the selected survey/band locally when CDS metadata is unavailable.
   Avoid routing the backup through CDS metadata, HiPS services or name resolution.
2. Fetch enough sky coverage and reproject all channels onto the exact target
   WCS/grid already produced by `survey_science.grid`. Retain the existing native
   sampling and safety limits. Preserve correct orientation, clipping and missing
   coverage. The current display can consume the resulting PNG/FITS products.
3. Preserve **RGB versus single-band** strictly. Retrieve provider-supplied RGB
   only. Do not assemble it locally or invent colour recipes. A colour-encoded
   grayscale image is not an RGB substitute. If no provider supplies eligible RGB,
   allow failure. For scalar requests, preserve the selected band too.
4. Record provider, release, bands/colour recipe and processing in provenance and
   cache identity. Do not silently reuse or overwrite a CDS product as though a
   differently processed backup were identical.
5. Try CDS main/secondary, then the eligible backup chain. Report concise progress
   and the successful source without preference controls or confirmation dialogs.
   Do not substitute a different survey or change RGB/band mode just to succeed.

Reprojection can use the installed Astropy/SciPy facilities, subject to explicit
accuracy tests. No new display architecture, central repository or dependency
installation has been proposed. Rhys accepted the provider plan. Bounded adapter
implementation and geometry/band tests are the next assignment for a new
conversation, subject to the handoff's RGB restriction.

Primary references, checked on 10 November:

- [SkyView survey catalogue](https://skyview.gsfc.nasa.gov/current/cgi/survey.pl)
  and [batch interface](https://skyview.gsfc.nasa.gov/current/docs/batchpage.html).
- [Legacy DR10 cutout documentation](https://www.legacysurvey.org/dr10/description/),
  [viewer URL examples](https://www.legacysurvey.org/viewer/urls) and
  [provider's server source](https://github.com/legacysurvey/imagine/blob/main/map/views.py).
- [Current STScI PS1 cutout documentation](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812251/PS1%2BImage%2BCutout%2BService).

## Implemented CDS message changes

Only `survey_worker.py` and `surveys.py` change production behaviour:

- Start: `Retrieving image from CDS...`
- First host failure: `CDS main server failed, attempting secondary...`
- Both hosts fail: `CDS image query failed. Please try again later.`
- Other worker failure: a short retrieval failure directing the user to
  “Blender controls”, with technical details retained separately.
- Success identifies CDS main server, secondary server or cached CDS image.

Full host/stage/exception details are stored separately in worker progress and
result JSON. The Blender poller relays each diagnostic once through
`diagnostics.report_error`, which reaches the console, the warning/error message
panel and an enabled optional console log. Completion also processes diagnostics
when the worker finishes between polls. Existing survey maps survive failure.

No “Attempting backup sources” message is shown yet, because no such attempt
occurs in this version. That transition belongs with the future adapters. Cache
keys, download limits, timeouts, display/materials and RGB/band selection remain
unchanged. No help or catalogue-query files were edited.

## Validation and limits

- [24 focused offline assertions](survey-message-checks/messages.json) from
  [the message check](../../../tools/check_stage31_survey_messages.py): primary,
  secondary and cache source labels; metadata/image retry messages in RGB and
  scalar modes; real worker-entry failure serialization; diagnostics deduplication;
  actual Blender commit; preservation after failure; optional console logging;
  technical message-panel content; generic handling of older/unexpected errors.
  The [captured optional log](survey-message-checks/diagnostics.txt) retains the
  two full simulated host failures.
- Existing [37 mirror assertions](survey-message-checks/mirrors.json),
  [47 science checks](survey-message-checks/science.json) and
  [64 Blender lifecycle/render checks](survey-message-checks/blender.json) passed.
  These retain RGB/FITS validation, WCS alignment, caching and saved/rendered maps.
- Inspected the actual [Region mapping sidebar](survey-message-checks/failure-panel.png).
  The final failure message wraps completely without hostnames or WinError text.
  Other Analysis panels were hidden only in the isolated capture driver. Its
  earlier popup capture was too narrow and was replaced by this sidebar capture.
- Python parsing and scoped whitespace checks passed. No full suite, catalogue
  requests or successful live CDS request was run. Provider retrieval samples
  have not been integrated into FRELLED or tested for rotated/sheared/all-sky WCS,
  wide-field mosaics, all bands, coverage edges or large-image limits.

Tests used isolated TEMP configuration/settings/work/repository paths and small
synthetic fixtures. An initial long test directory exceeded Windows path limits;
the shortened fixture root passed. The live PS1 probe initially needed its table
parser corrected. Background runs retained the unrelated extension-cache warning.
No user projects, normal preferences, supplied FITS or durable PNGs were modified.
