# Advanced catalogue queries — 26 November 2026

Source fixes for Rhys's advanced NED waiting and SIMBAD array-column reports.
Rhys subsequently confirmed both fixes on his examples. The later
[NED diagnosis](../beta-ned-diagnosis/README.md) supersedes this report's original
live-NED limitation and records verified access with remotely queued jobs.
No extension/installer was rebuilt, no manual export was changed and nothing was
pushed. Practical user review and native Linux checks remain pending.

## `viewer/catalogue_services.py` and `catalogue_results.py`

The live SIMBAD `TAP_SCHEMA.columns` reply reports numeric `arraysize=-1` for
ordinary scalar fields, including `ra`, `dec`, `oid` and `rvz_redshift`. The old
test treated any nonempty size other than `1` as an array. Consequently the
default redshift filter failed with the generic expert-query error.

Unspecified `-1` sizes now count as scalar, while positive vector sizes,
multidimensional sizes and `*` remain arrays. Explicit array datatypes are also
recognised. Character/string sizes retain their existing text-length meaning.
The [captured live metadata](simbad-metadata.vot) is a retained regression fixture.
Reloading SIMBAD columns replaces already-loaded incorrect metadata.

Default role mappings and default displayed columns avoid genuine arrays. The
automatic builder lists selected array-column names in its error. Before/after
download conditions also name the unsupported column. Explicit expert ADQL and
cached display selections are retained.

The corrected live preset metadata passed an automatic-builder query containing
its six usual mapped columns and a known-redshift condition: a 0.001-degree field
at RA 23.4621, Dec 30.6599 returned **two rows** through both synchronous retrieval
and the actual advanced asynchronous path. The asynchronous request selected the
**Harvard mirror** and completed. [Initial live report](live.json),
[asynchronous follow-up](live-async.json).

## `viewer/catalogue_worker.py`

Both basic and advanced NED use the same NED TAP service. There was a relevant
transport difference: the basic route uses synchronous queries below a one-degree
radius, while advanced downloads always used asynchronous retrieval. Small,
non-expert object-table queries with sky mappings now use the basic synchronous
route. Large fields, expert queries and other tables retain asynchronous
retrieval. The [NED TAP guide](https://ned.ipac.caltech.edu/Documents/Guides/Interface/TAP)
also recommends synchronous retrieval for small-area searches.

The original queued job was not reproduced. Live NED requests here failed
certificate verification before metadata or job submission. That is a limitation
of this check, not an established explanation of Rhys's waiting report. No trust
store, TLS verification, service address or mirror policy was changed.

## `viewer/query_transport.py`, `catalogue_services.py` and worker entry points

The advanced loop previously had a twelve-minute allowance but no count limit.
Both asynchronous implementations now stop after the configured number of
nonterminal service checks. The status shows the current count and maximum.
Completion on the final allowed check succeeds. Otherwise the error identifies
the service and points to "Maximum retries" in "Survey mirrors". Existing job
cleanup still runs, including retained cleanup state if deletion fails.

The existing elapsed-time allowance and HTTP connection retry policy remain.
This count is not a strict wall-clock deadline: each check can involve bounded
HTTP requests. The original remote query is not repeatedly resubmitted as a
new job. Basic paginated NED jobs apply the limit per asynchronous page. Advanced
jobs apply it per asynchronous region query. Metadata/synchronous requests retain
their existing finite HTTP retry policy.

`catalogue_queries.launch` and `query_import.start` snapshot the preference into
the worker request. `catalogue_worker.main` and `query_worker.main` apply a scoped
limit, defaulting to ten for older requests. Failed scopes restore the previous
value. Changes to the setting apply to subsequent requests.

## `viewer/survey_sources.py` and `survey_mirrors.py`

"Maximum retries" appears beneath the catalogue mirror checkboxes, defaults to
**10**, and accepts 1–1000. It persists in the existing user-wide management
settings. It is independent of "Fix sources", project saves and the tenth-opening
mirror reset. The inspected [panel screenshot](catalogue-retries.png) uses the
production draw in an isolated review tab. The mirrored source choices themselves
are unchanged and are not newly applied to NED or SIMBAD.

## Validation and retained output

[`tools/check_beta_advanced_queries.py`](../../../tools/check_beta_advanced_queries.py)
passes [55 focused checks](focused.json): the captured SIMBAD metadata through
preset/column completion and the automatic builder, scalar/vector distinctions,
named array errors, safe default mappings, setting persistence, all five advanced
providers' exact waiting limits and cleanup, completion on the final check, the
basic NED waiting limit, small/large/expert routing, frozen preference propagation
through both worker entry points and registration/unregistration.

Existing focused suites also pass: [86 core](core.json), [46 transport](transport.json),
[13 basic network](network.json), and [23 catalogue mirror](mirrors.json) checks
(**168 total**). These retained scientific conditions, result handling,
ambiguous-submission refusal, cleanup, HTTP retry and mirror contracts.

Checks ran in Windows Blender 5.2.1 with separate existing resource profiles,
repositories, management settings and output folders under
`../Beta Release Testing/OS1/`: `adv2`, `advc`, `advt`, `advn`, `advm`, `advui` and
the named `Jobs/adv-live` / `Jobs/stage31-catalogue-mirrors` folders.
An initial focused harness lacked its required project folder and was corrected
before the passing run. No normal preferences, supplied FITS inputs or durable
image repository were touched. Task-owned GUI windows exited after capture.

The live probe tool is `tools/probe_beta_advanced_queries.py`; its diagnostic NED
polling also has a ten-wait ceiling. `tools/review_beta_catalogue_retries.py`
captures the panel. Affected/check Python syntax and scoped whitespace checks pass.
The known native executable remains
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
