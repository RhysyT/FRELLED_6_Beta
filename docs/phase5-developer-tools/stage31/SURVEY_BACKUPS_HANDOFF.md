# Phase 5 Stage 31 — survey-image backup implementation handoff

10 November 2026. Rhys accepted the multi-service recommendation and confirmed
that the revised Region mapping messages are more user-friendly. He will request
implementation in a new conversation. This handoff records that agreed scope,
including his additional RGB restriction. Implementation and actual checks are now
recorded in [the implementation report](SURVEY_BACKUPS_IMPLEMENTATION.md).
The remainder preserves the agreed assignment and acceptance criteria.

## Next assignment

Implement automatic independent backup sources for **survey-image retrieval**.
Keep the existing CDS main/secondary attempts first, then try an eligible backup
for the selected survey. Leave catalogue queries outside this assignment.

| Selected survey | Agreed primary backup after both CDS hosts fail |
| --- | --- |
| Legacy DR10 | Legacy Surveys viewer cutouts |
| GALEX | Legacy Surveys viewer cutouts |
| Pan-STARRS | STScI Pan-STARRS image service |
| SDSS | NASA SkyView |
| DSS2 | NASA SkyView |
| 2MASS | NASA SkyView |

Retain the requested survey and single-band selection. The research also found
Legacy SDSS/PS1 RGB and g/r/i cutouts, but those are incomplete alternatives to
their full band sets. They are optional additional eligible routes, rather than
a reason to substitute a missing band. No general independent equivalent was
established for arbitrary Custom HiPS identifiers/URLs.

### RGB restriction — explicit user decision

**Retrieve RGB images supplied by an external provider. Do not generate RGB
images in FRELLED.** Do not combine downloaded scalar bands locally, construct
colour channels or invent new colour recipes to fill a gap. A provider's existing
RGB image/composite service is eligible. If no eligible provider supplies RGB for
that request, let it fail normally. Never fall back from RGB to single-band or
from single-band to RGB. A coloured grayscale rendering is not a substitute.

Geometric reprojection/resampling of an already supplied RGB image is still part
of alignment, not permission to synthesise a new colour composite. Provider
processing and visual appearance may differ from CDS, as Rhys explicitly accepts.
The earlier research's possible RGB assembly recipes are superseded by this rule.
Documented capability is not proof that every recommended RGB route will work.

## Behaviour and implementation constraints

- Automatic fallback should be quiet at the point of use. No provider-preference
  control or confirmation dialogue. Keep concise Region mapping progress such as
  “Retrieving image from CDS...”, “CDS main server failed, attempting secondary...”
  and, when an actual backup attempt begins, “CDS image query failed. Attempting
  backup sources...”. Replace progress with the successful image source or a short
  final failure. Preserve full technical errors in console, Blender controls and
  the optional log without repeatedly relaying the same diagnostic.
- Backups must work when **CDS metadata as well as image retrieval** is unavailable.
  Use numeric coordinates and local survey/band knowledge. Do not route the backup
  through CDS name resolution, MocServer or a CDS-backed HiPS intermediary.
- Preserve `survey_science.grid`'s sky footprint, native-sampling policy, dimensions
  and safety limits. Reproject provider cutouts to that grid where necessary.
  Validate orientation, coverage, returned WCS, requested band and RGB/scalar type.
  Keep source display/material construction reusable unless a concrete issue
  requires a bounded change.
- Retain project-owned `Assets/Surveys/` storage and the existing project-folder
  requirement. No expansion of the central image repository. Distinguish provider,
  release, band/RGB product and processing in provenance/cache identity. Preserve
  existing CDS cache compatibility or handle it explicitly. Never overwrite a CDS
  product with differently processed backup data under the same identity.
- Retain contained/cancellable workers, busy-state cleanup, source/region-change
  checks and preservation of previous maps after failure. A partial multi-region
  download must not silently leave a mixed incomplete commit.
- Do not change the supplied FITS, protected reference source, normal preferences,
  help wording or Roadmap. Use `work_paths` and isolated settings for checks. No
  dependency reinstall, unrelated feature work or Git push is authorised.

## Starting points and evidence

Read repository `AGENTS.md` and `docs/CURRENT.md`. Read `docs/BLENDER_WORKFLOW.md`
before Blender execution, and the Stage 27 storage report if changing cache/save
ownership. The focused [research report](SURVEY_BACKUPS.md) contains official
provider references, request details, live observations and limitations.

Authoritative code is under `FRELLED 6/viewer/`:

- `survey_catalog.py`: six built-in survey families, selected bands, native
  sampling and existing RGB product identifiers.
- `survey_worker.py`: metadata/cache lookup, both CDS endpoint loops, retrieval,
  PNG/FITS validation, result serialization and structured progress diagnostics.
- `survey_science.py`: target WCS, footprint and native-resolution grid.
- `surveys.py`: project-owned request setup, contained job lifecycle, progress
  relay, atomic map staging/commit and source labels.
- `diagnostics.py`: console/error-panel/optional-log routing. Reuse its public
  reporting mechanism rather than adding another logging system.

Current checkpoint `fd04140` contains research and the message improvement.
Relevant checks: `tools/check_stage31_survey_messages.py`,
`tools/check_stage29_survey_mirrors.py`,
`FRELLED 6/tools/check_surveys_science.py` and
`FRELLED 6/tools/check_surveys_blender.py`.
`tools/probe_stage31_survey_backups.py` is a bounded research probe, not a production
adapter. Reuse the retained observations rather than routinely repeating them.

What was actually established:

- Fifteen small payloads near NGC 2903 decoded successfully: six RGB images and
  nine scalar/multi-band FITS responses. This is not a complete band/coverage test.
- Legacy silently returned only `gri` when asked for SDSS `ugriz` or PS1 `grizy`.
  Check FITS band headers, not just HTTP status or plane count. Its 2MASS layer
  returned HTTP 500 and is not a dependable route.
- Legacy documentation/source disagree about maximum size (512 versus 3000).
  Large outputs were not tested. STScI can pad at skycell boundaries. Arbitrary
  rotated/sheared grids, wide mosaics and coverage edges remain untested.
- Existing message work passed 24 new assertions, 37 mirror assertions, 47 science
  checks and 64 Blender checks. Its native failure sidebar was inspected and Rhys
  subsequently confirmed the improved messages. No successful live CDS request
  or full-suite run was claimed.

## Acceptance checks for implementation

Use small deterministic responses to simulate both CDS hosts failing at metadata
and cutout stages. Establish eligible backup success, provider-to-provider failure,
all-sources failure, cancellation and preservation of existing maps. Prove there
is no local RGB generation and no RGB/scalar or missing-band substitution.

Verify target alignment numerically for ordinary and rotated/sheared celestial
WCS, plus footprint boundaries, provider size limits, partial coverage and native
sampling. Check cache/provenance separation, reuse and source labels. Run focused
Blender lifecycle/save/reopen checks and inspect the relevant native progress,
success and failure UI. Use a few bounded live requests where services permit,
clearly separating them from mocked coverage. Do not rerun unrelated settled
benchmarks. Record actual checks and unresolved limitations, update CURRENT and
make a local checkpoint. Stage 31 and Phase 5 remain open.
