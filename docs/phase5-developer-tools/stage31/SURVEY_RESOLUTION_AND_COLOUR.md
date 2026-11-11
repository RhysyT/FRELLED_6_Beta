# Stage 31 — resolution limits and preferred colour sources

11 November 2026. Rhys confirmed retrieval works, then reported that the initial
backup size refusals made ordinary radio-sized fields unusable. This supersedes
the size policy and RGB routing in [the initial implementation](SURVEY_BACKUPS_IMPLEMENTATION.md).
Stage 31/Phase 5 remain open for review. No catalogue queries, help wording,
Roadmap content, supplied FITS or protected references were changed.

## Resolution instead of refusal

Rhys's understanding of CDS was correct: `survey_science.grid` already reduces
output dimensions to the FRELLED pixel cap while retaining sky boundaries.
The initial backup implementation incorrectly treated provider pixel budgets
as reasons to refuse these fields. It now increases provider pixel size and
coarsens the target grid when necessary. The region footprint, orientation,
aspect and native sampling floor remain intact. Pixel dimensions are reduced,
including the north-up source envelope and interpolation margin. The result is
not an oversized texture made by upsampling a small provider image.

Legacy uses its conservative 512-pixel limit, SkyView 4096 and direct SDSS 2048.
The existing user-set FRELLED cap also applies, including smaller values. If it
is disabled, the provider budget still applies. The arbitrary five-degree backup
cutoff is removed. A field must still fit within a valid single TAN hemisphere.
No exposure mosaics are built.

**STScI has a different kind of limit.** PS1 `size` describes a native 0.25″-pixel
extraction, up to 6000 pixels (about 25′). `output_size` controls the JPEG display
size, not the native field extracted, and has no effect for FITS. Thus a 20′ field
can fit within the native extraction while its final map is coarsened to the
FRELLED cap. A field beyond about 25′ cannot be made available from this service
by changing output resolution alone. Its RGB/g/r/i requests can continue to the
Legacy PS1 layer at coarser sampling. No independent wider-field z/y route has
been established. Native skycell edge padding/partial coverage also remains.
See [STScI PS1 documentation](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812251/PS1%2BImage%2BCutout%2BService)
and [the extraction/display parameter distinction](https://hla.stsci.edu/fitscutcgi_interface.html).

## DSS2 and SDSS colour

CDS main/secondary remain first. DSS2 RGB now prefers **ESA DSS2 HiPS**, with
SkyView retained afterwards. ESA hosts the pre-coloured `CDS/P/DSS2/color` product
(2019-05-07 release), rather than SkyView's different IR/Red/Blue composite.
The provider's [properties](https://skies.esac.esa.int/DSSColor/properties) describe
the original red/blue plate sources and provider-generated colour composition.
FRELLED reads those existing RGB pixels without constructing colour channels.

`survey_hips.py` directly reads ESA's RGB pyramid over HTTPS. There is no CDS
cutout/metadata/name-resolution dependency. It selects an appropriate pyramid
level, computes exact HEALPix interpolation neighbours, fetches the required
provider tiles and samples all RGB channels with the same geometric weights.
Reading the existing tiled survey does not construct a mosaic from source
exposures. Rotation, frame changes, RA wrapping, polar transitions and tile borders
are handled in sky coordinates. A 256-tile request budget selects a coarser level
when necessary, rather than refusing or cropping the field. Raw tiles remain in
job scratch space. The validated final map remains project-owned.

SDSS RGB now uses **SDSS SkyServer DR20**, then Legacy, then SkyView. It requests
the provider's ordinary colour JPEG with no overlays. Scalar bands retain their
existing routes. The [current API](https://skyserver.sdss.org/dr20/Support/Api)
documents direct image cutouts. DR20 is the current service release, while
[SDSS's imaging account](https://sdss.org/dr20/imaging/tools/) says the final imaging
calibration was released in DR13. Provenance records that distinction.
The [public service source](https://github.com/sciserver/SkyServerWS/tree/master/Sciserver_webService/ImgCutout)
calls its projection `TANProjection`, but its actual direction-vector equations
describe FITS SIN. Alignment uses those equations and its screen-centre/row
convention, rather than relying on the class name or an approximate TAN mapping.
JPEGs do not carry returned WCS, so this is a source-derived geometry contract.
Black JPEG support is conservatively treated as transparent, and grayscale/error
responses are refused.

SkyView's intermittent invalid RGB identifier now receives one bounded retry.
Persistent failure includes a bounded response excerpt in technical diagnostics.
This does not diagnose Rhys's earlier response, whose body was not retained.
No local change to SkyView's colours or band recipe is applied.

## Cache, dependencies and checks

Backup cache identity is version 2, including the provider/product/processing and
actual coarsened grid. Existing version-1 backups are retained, but not silently
reused for changed processing. CDS version-1 keys are unchanged. The existing
contained worker, cancellation, diagnostics, source/region checks and atomic map
transaction are reused. Failed later regions still preserve all previous maps.

With approval, `astropy-healpix` 2.0.1 was added to the disposable Blender Python
using its binary wheel and `--no-deps`. Existing scientific packages and system
Python were not changed. This dependency must be included in future release
bundling. It is imported only for the direct ESA route.

Retained evidence in [survey-refinement-checks](survey-refinement-checks/):

- [232 offline assertions](survey-refinement-checks/offline.json), including all
  earlier band/mode/cache/failure checks, 20′ fields with default/disabled/smaller
  FRELLED caps, preserved footprint boundaries after coarsening, degraded Legacy
  scalar/RGB retrieval, STScI native/output limits, and SkyView retries. An
independent [published HPX tile WCS](https://github.com/hipspy/hips/blob/master/docs/drawing_algo.rst)
  validates HiPS JPEG addressing. Smooth
  spherical RGB fixtures validate interpolation across tile borders, coordinate
  wrapping, Galactic conversion and the polar/equatorial transition. SDSS geometry,
  provider order and refusal of invalid/missing RGB are checked separately.
- [29 Blender assertions](survey-refinement-checks/blender.json) cover contained
  offline workers and project caches for Legacy, PS1, direct SDSS and ESA, packed
  pixels, source labels, cancellation, stale source/region rejection, transaction
  rollback, failure preservation and save/reopen. [Native checks](survey-refinement-checks/gui.json)
  repeat these. Inspected [progress](survey-refinement-checks/progress.png),
  [ESA cache success](survey-refinement-checks/success.png) and
  [failure](survey-refinement-checks/failure.png) stage actual production strings
  in the native sidebar, with the cancellable busy layout. They establish layout,
  not live transfer timing. The small pre-existing native shutdown allocation
  diagnostic remains (679 bytes), without final-run draw exceptions.
- Existing [37 mirror](survey-refinement-checks/mirrors.json),
  [47 science](survey-refinement-checks/science.json),
  [24 message](survey-refinement-checks/messages.json) and
  [64 Blender/render](survey-refinement-checks/surveys-blender.json) checks passed.
  Total: 433 focused assertions, excluding the duplicate native run.
- [Four bounded live successes](survey-refinement-checks/live.json) used synthetic
  20×20 radio cubes with 1′ pixels and 20′ regions: ESA M33 1199×1199, ESA near M33
  512×512, degraded Legacy 503×503 and direct SDSS 512×512. A [further SDSS request](survey-refinement-checks/live-sdss.json)
  exercised its full provider budget, returning 2039×2039 over the same footprint.
  Inspected [M33 DSS colour](survey-refinement-checks/m33-esa.png),
  [nearby ESA colour](survey-refinement-checks/nearby-esa.png),
  [degraded Legacy](survey-refinement-checks/legacy-wide.png) and
  [direct SDSS](survey-refinement-checks/sdss.png). These are retrieved provider
  colours after geometric alignment, not locally assembled RGB.

Python parsing, evidence-link and scoped whitespace checks passed. Test settings,
repositories, projects and Blender preferences were isolated in TEMP. No full
suite, live CDS success, new catalogue queries, all-band live matrix, new wide-field
STScI live test or survey animation/export check was run. Broad-field SDSS absolute
astrometry and all-sky visual colour consistency have not been independently
measured. Normal project/image assets and preferences were left untouched.
