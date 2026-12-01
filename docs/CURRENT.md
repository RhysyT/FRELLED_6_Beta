# Current handoff — Stage 47 query feedback, 2026-12-01

## Scope and next action

Rhys accepts the first user-testing feedback round (Stages 46 and 47) as complete.
The final runtime correction is committed as `7a9d34f`.
"Survey mirrors" has an "SDSS release" dropdown above "Maximum retries"
in the "Catalogues" column, offering DR12–DR19 with DR19 as the default. It affects
online query pages. Direct image retrieval retains its existing choices.

Basic marker queries now retain completed NED/SIMBAD results when the other
provider fails. The panel gives a short availability warning. Detailed errors go
to the console and worker log. Fully unavailable fields are skipped, while usable
fields can still import. If neither service succeeds anywhere, existing markers
are retained. Enabling "Objects" also enables "Redshifts", which users can then
turn off. Its existing callback still enables "Range".

[Stage 47](stage47-query-feedback/README.md) records implementation and evidence.
The full isolated check passes 46 native assertions plus 131 focused existing
query assertions. A follow-up corrects the legacy chart URL, with 46 native
assertions passing again. DR16's actual sky image and Explore details were checked
live. DR12/DR17 returned remote database errors. Marker outage tests use offline
fixtures. **Next: in a new conversation, build the updated Windows direct-install
ZIP incorporating the accepted spectral and query changes.** No new package has
been built in this chat. Linux packaging, publication and pushes remain outside
scope. The accepted Windows ZIP predates these feedback changes.

Development remains on `phase3-project-assets`. Phase 5 is accepted at
`phase-5-complete`. Main retains Phase 2. The public
[beta repository](https://github.com/RhysyT/FRELLED_6_Beta) is the sole origin.
The archived private backup must receive no pushes. Use local commits for
meaningful versions. [Git scope](LOCAL_GIT.md).

## Query implementation and checks

`viewer/survey_sources.py` persists the SDSS query release independently of source
checkboxes and their reset. `survey_mirrors.py` draws the release selector.
`queries.py` snapshots the choice, and `query_links.py` builds release-specific
browser routes and labels. DR12–DR16 now use the actual `image.aspx` chart page,
correcting the earlier description-page link. DR17–DR19 use
the modern route. The feature report explains the distinction between the verified
SkyServer pages and the newest overall SDSS data release. No image worker changes
were needed. Enabling "Objects" sets the existing editable redshift property.
Saved query settings are not forcibly rewritten at startup.

`query_worker.py` records success/failure per provider and field. Only a completed
provider response contributes rows. `query_import.py` commits the available fields
and selects a short warning. The Basic cache adapter in `catalogue_queries.py`
records requested/successful providers and failures, and labels cached tables
with their actual successful sources. Empty successful responses remain valid.
Advanced query execution, browser results and existing scientific filters retain
their separate paths.

The full run is `../Beta Release Testing/S47/r4`. Its 46 native assertions cover
release persistence, all eight links, a Basic DR16 browser action, image-source
independence, Redshifts overrides, both outage directions, both-down retention,
empty responses, mixed fields and actual marker/cache commits. The checked
expected worker manifest path is 145 characters. Resources and settings were
isolated, and no task-owned Blender process remains.
The corrected-route native rerun is S47/r5. Live browser checks reproduced the
SDSS database error separately from the legacy URL bug.

Existing query-links, marker-import and lifecycle suites pass 83/42/6 assertions.
The browser-only cases now explicitly disable Redshifts after testing Objects,
reflecting the newly requested default. They run through the maintained execution
wrapper because the general runner's script inventory remains stale. This is not
a full regression run. New help entries are placeholders for Rhys to complete.
Other user help/manual/instruction edits remain untouched.

## Accepted spectral feedback

Rhys confirms all Stage 46 changes, including the final Manual tooltip and Whole
Cube mask exception. Spectra have an independent FITS chooser, with one-way
synchronisation from Display/Analysis. Displayed regions transfer through world
coordinates into the spectral cube, including ranges, masks and extraction
positions. Explicit widths use that cube's pixels. Fitted positions transfer back.
Other FRELLED panels become available once extraction finishes, while the plot
remains open. A single spectral job/preview remains supported, and saves, folder
changes and spectral output renames retain their existing preview guards.

[Stage 46](stage46-spectral-feedback/README.md) retains 262 passing focused
assertions and its visual evidence. Its final native run is S46/r5, with existing
suites in S46/rg2. Unselected Whole Cube regions are omitted from mask snapshots.
Selected ones remain valid targets but never mask another region automatically.
The [pre-Stage 47 handoff](CURRENT_ARCHIVE_2026-12-01_PRE_STAGE47.md) preserves the
preceding implementation detail and earlier spectral checks.

## Accepted Windows installation

Rhys accepts Stage 39 and the Windows self-contained direct installation. The
latest accepted ZIP is version `6.0.0-beta.20261130.2`, in
`../Beta Release Testing/B4/d47/packages`, built from source `a180cb9`.
[Stage 45](stage45-direct-install/README.md) and its
[cleanup follow-up](stage45-direct-install/CLEANUP_FOLLOWUP.md) retain evidence.
The original SciPy DLL-loading trigger remains unknown. The reproduced teardown
import bug was corrected in that candidate.

Native extension activation asks for a working folder once, then reuses its
per-extension setting. Disable/enable and updates preserve it. Uninstall removes
the setting but retains external projects. Native projects reopen through Blender
with the extension enabled. Source and isolated installed sessions retain their
launchers. Trusted script startup, session keymap and preference cleanup retain
the accepted behaviour. `Open_FRELLED.cmd` continues to read this source checkout,
so development needs a restart, without building or reinstalling a ZIP.

Source delivery remains exact upstream source links beside binary downloads,
with verified internal archives as fallback. Developer ZIP delivery is separate.
[Release policy](../LICENSING.md). Read the Docs, release automation and Linux
extension delivery remain deferred. No dependency reinstall is needed for these
spectral changes.

## Accepted renderer and retained limits

Eevee remains the default and Direct GPU optional. Rhys confirms practical gains
on Gallifrey with [Linux beta.6](phase6-installation/beta6/README.md), satisfactory
clipping and volume blinking. [Stage 39](stage39-direct-gpu/RESULT_39C.md),
[opaque drawing](stage39-direct-gpu/OPAQUE_RESULT.md) and
[scalar/colour basis](stage39-direct-gpu/RESULT_39A.md) retain bounded evidence.
Figures/animations use Eevee and restore state. Transparent ordering, cursor
occlusion, mesh artifacts and exact mixed-colour parity remain accepted limits.
Direct GPU requires the supported single-volume display path.

Float TIFF32/EXR32 transfers, cached per-volume pages and half precision retain
their passing evidence. Preserve selectable objects/outlines, colour inheritance,
independent channel filtering, visible-FITS slice cursor locking and exact clipped
map faces. [Storage](phase5-developer-tools/stage27/README.md) retains immutable
shared images, packed reopen and guarded relocation/deletion. Only confirmed
Project management operations may move/delete shared image sets.

The [21 November regression report](regression-suite/2026-11-21/README.md) retains
178 passing entries across a full run and focused reruns, plus 24 browser
assertions. [Accepted testing scope](regression-suite/2026-11-13/ACCEPTANCE_SCOPE.md)
excludes repeated live services, development-project backwards compatibility and
capacity stress runs. [HTML export](manual-export/README.md) retains its previous
54-page/259-link evidence. Rhys's newer help edits await re-export. NED async,
headset/VR, wider GPU coverage and asset recovery retain their existing limits.

Use `work_paths` for disposable outputs. Preserve supplied FITS, durable image
repositories, project assets and earlier retained evidence.
