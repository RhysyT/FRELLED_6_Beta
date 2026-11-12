# Stage 31 — persistent survey sources and opaque maps

12 November 2026. Rhys accepted source selection and confirmed opacity works as
intended. Stage 31/Phase 5 remain open.

## Source selection

The collapsed "Survey mirrors" panel follows "Safety limits" in "FITS
Management". Its heading uses the shared `panel_help.heading` function and
normal help icon. Rhys supplied the help page and a server-restrictions note for
Region mapping. The completed "A chain of mirrors" section explains image limits
before listing the survey/band search routes. Its draft "Fix choices" reference
was corrected to the actual "Fix sources" label, and the tenth-opening text now
describes re-enabling sources for subsequent image requests. These documentation
changes were checked against the maintained source. No runtime changes were
made in the help follow-up.

The seven checkboxes are CDS main, CDS secondary, ESA DSS2 HiPS, SDSS SkyServer,
STScI Pan-STARRS, NASA SkyView and Legacy Surveys. Their order approximates
priority. Actual survey/band eligibility and routing are unchanged, including
Legacy's earlier priority for the Legacy/GALEX products and ESA for DSS2 RGB.
Disabled sources are excluded before retrieval, including metadata requests.
If none can supply the selected product, the message directs the user to
"Survey mirrors".

Choices are user-wide in the existing FRELLED management settings, independent
of saved projects and Blender preferences. New settings default to all enabled.
Connection failures/timeouts, HTTP 5xx, 408 and 429 uncheck the affected source.
Later regions in the same unfixed request skip it immediately. The worker's
progress carries failures to the main process, which persists the checkboxes
even when no map is committed. Local file errors, coverage/validation errors,
404 responses and size refusals do not establish an outage. SkyView's retry
wrapper now preserves the underlying exception for availability classification.

Every tenth opening uses the existing central-repository counter and lock.
It re-enables every source, including manually unchecked sources, even when
storage warnings are off. The existing once-per-process startup guard remains.
"Fix sources" prevents both automatic unchecking and periodic re-enabling.
Only checked sources are tried and their existing fallback order is retained.
Unchecked sources remain editable for manual retries.

Implementation: `viewer/survey_sources.py` owns persistent choices,
`survey_mirrors.py` owns native controls, `survey_worker.py` filters routes and
reports availability, `surveys.py` relays failures, and
`image_repository.record_opening` resets choices inside its existing lock.
No image repository relocation/deletion or project-save contracts changed.

## Opacity and wording

Previously "Opaque" multiplied source alpha by 1, so alpha holes/fractional
coverage could still reveal another map. It now connects emission directly to
the material output and uses Eevee's Dithered rendering with no transparent
shader in the active path. "Transparent" restores the existing alpha × opacity
mix and Blended rendering. The opaque footprint is fully opaque, including
pixels carrying missing-coverage alpha. Their RGB colour can be black.
Saved materials receive the same upgrade during scene setup, preserving their
appearance settings and retaining the transparent branch for later use.

Oversized STScI Pan-STARRS z/y refusals now return exactly:

> Image not shown : STScI z/y images cannot be larger than 25'. Reduce the region size and try again.

The native field refusal remains separate from source availability. RGB/g/r/i
fallbacks remain unchanged. The "Load data" tooltip starts "Load the data using
recommended automatic settings." Its second sentence is unchanged.

## Validation and limits

- 37 focused checks passed in Blender 5.2.1, including native properties,
  persistent choices, the actual tenth-opening counter with storage warnings
  disabled, fixed choices, disabled CDS metadata/image routes, multi-region
  backup outages, outage classification, exact z/y worker messages, saved
  material upgrade and unregister/register cleanup.
- Eevee rendered two separated overlapping planes with zero and fractional
  front-image alpha. Both opaque halves occluded the green rear plane.
  Switching to Transparent exposed the rear plane, then Opaque covered it again.
- 232 deterministic provider/WCS/cache checks, 24 progress/diagnostic checks,
  47 existing survey science checks and 64 existing Blender survey checks passed.
  The latter include saved-project reopen and a scalar-map render.
- Native collapsed and expanded panel captures were inspected. The earlier
  tall Project management/recreation panels were hidden for these captures only.
  The expanded capture uses a temporary panel identifier to avoid saved collapse
  state. Production panel defaults were not changed for the capture.

Retained evidence: [source checks](survey-source-checks/source-checks.json),
[providers](survey-source-checks/provider-checks.json),
[messages](survey-source-checks/message-checks.json),
[science](survey-source-checks/science-checks.json),
[Blender](survey-source-checks/blender-checks.json),
[collapsed panel](survey-source-checks/mirrors-collapsed.png),
[expanded panel](survey-source-checks/mirrors-expanded.png),
[opaque render](survey-source-checks/opaque.png) and
[transparent render](survey-source-checks/transparent.png).

All checks used isolated management settings, repositories, projects and Blender
configuration below TEMP, via `work_paths`. Initial sandbox runs could not access
TemporaryDirectory download folders, so the completed checks ran with approval
outside the sandbox. The standard regression runner stopped at its existing
script-inventory audit (several recent Stage 29–31 scripts plus the new check
are unlisted). Its two selected survey checks were executed directly through
the maintained helpers instead. No inventory cleanup was included here.

No live survey request, full regression suite or repeat of Rhys's whole-M33
SDSS case was performed. The opacity evidence establishes the corrected shader
behaviour, while Rhys's original scene remains a useful visual checkpoint.
No push, Roadmap edit, catalogue-query change or shared-image cleanup was made.
