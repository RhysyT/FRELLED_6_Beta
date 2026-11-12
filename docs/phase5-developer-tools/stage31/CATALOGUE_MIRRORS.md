# Stage 31 catalogue mirrors and empty NED results — 12 November 2026

Implemented for Rhys's review. Phase 5/Stage 31 remain open. No push authorised.

## Live findings and supported routes

The [Harvard](https://vizier.cfa.harvard.edu/) and
[South African](https://vizier.idia.ac.za/) VizieR mirrors returned catalogue
searches, full column definitions, RC3/M33 and HIPASS objects, spectral values
and Sesame/M33 coordinates. Both tested `/TAPVizieR/tap/availability` and
`/tap/availability` paths returned HTTP 404 on both mirrors. They supply the
ASU `/viz-bin/votable` interface used by the new adapter, rather than the TAP
interface used by the existing implementation. The Harvard landing page also
advertises both mirrors during the CDS outage.

`viewer/vizier_mirrors.py` keeps main CDS TAP first, with a four-second bounded
availability check. Enabled backups follow Harvard, then South Africa. Exact
table discovery and keyword searches use ASU metadata. The worker uses the
structured specification directly, without attempting to parse expert ADQL.
Main TAP submission, UWS ownership, cleanup and other providers retain their
existing paths. A source's connection failure is retained for the worker run
and reported to the parent, which updates persistent choices. Query errors,
budgets, missing tables and empty results do not disable sources.

The native "Survey mirrors" panel now has image and catalogue columns. The
three catalogue choices govern VizieR and the sky-only Sesame fallback.
"Fix sources" and every-tenth-opening reset cover both columns. Narrow panels
use shorter labels, with full names in tooltips. SIMBAD's existing direct
Harvard/Strasbourg selection remains independent. Sesame races enabled CDS,
Harvard and South African endpoints within its existing shared deadline.
Sesame reads choices but does not write preferences or disable sources.

The result manifest records `vizier_root`, `protocol` and the mirror retrieval
note. Documentation, object links and HTML snapshots retain the successful
mirror. Saved roots are checked against the fixed allowlist.

## Scientific and budget contracts

ASU returns some sky columns as sexagesimal strings, where TAP returns numeric
degrees. The adapter converts `hms`/`dms` columns to masked numeric degrees under
the same names, including zero-row tables, preserving existing preset mappings.
Original coordinate metadata is adjusted to match the numeric representation.
Both RC3 and HIPASS presets were tested. Full metadata requires `-out=**`.
Tiny radii use fixed decimal notation because ASU did not reliably interpret
the scientific-notation probe.

For standard equatorial coordinate mappings, ASU retrieves the bounding cone.
Alternative mappings require a bounded full-table read. The complete candidate
response must fit row and byte budgets before local before-download filters run.
Nested ALL/ANY/NONE conditions retain the existing evaluator semantics. Condition
dependencies are retrieved. Rows without usable mapped positions are excluded
when the query has coordinate mappings. Existing worker footprint clipping still
applies to previews/markers, including the exact FITS pixel rectangle.

ASU truncation warnings and error status are rejected. A filtered subset of a
truncated response is never accepted as complete. Large candidate fields may
therefore need narrowing or a higher budget even when few rows would match the
filters. Expert ADQL/joins still require the main CDS TAP service and produce an
explicit explanation if a mirror is selected. No substantial GUI restructuring
was needed. Rhys's existing help is preserved, with only a catalogue placeholder
added for his wording.

## NED diagnosis

The preserved 9 November VC1 advanced request treated NED `z` as optical velocity.
It generated `z BETWEEN 5832.69075717525 AND 9633.23217960305` alongside the basic
redshift restriction `z BETWEEN 0.019455762149877875 AND 0.03213300375823014`.
These are contradictory. Rhys said he may have changed the convention. The
NED "Galaxy" selection compiles to `prefphytype IN ('G')` and a three-row live
version with the mapping restored to `REDSHIFT` returned galaxies. This is
evidence for that saved advanced request, not a replay of every basic browser
interaction or a claim that every expected H I detection was recovered.

The zero rows then exposed a separate worker bug: an untyped empty array had
floating dtype and failed in-place Boolean `&`. The footprint mask now declares
`dtype=bool`. Empty and nonempty synthetic NED tables pass evaluation. Native
preset assignment checks confirm that NED and SIMBAD assign `REDSHIFT`, while
RC3 and HIPASS assign `OPTICAL`. No stored user query, project or FITS input was
modified. For the retained NED query, restore "Spectral convention" to
"Redshift" and download again so its automatic region rule is regenerated.

## Validation and evidence

- `tools/check_stage31_catalogue_mirrors.py --live`: **42** checks. Offline
  failover, disabled sources, persistent policy, null/empty coordinates, nested
  filters, budgets, semantic errors, link allowlist and South African Sesame.
  Live search, metadata, nonempty RC3/HIPASS, filtered/empty fields, actual
  worker cache/evaluation/HTML on each mirror, both Sesame endpoints, corrected
  NED query and UWS cleanup. [Retained results](catalogue-mirrors/checks.json).
- Existing numerical core **86**, TAP transport **46**, SIMBAD mirrors **34**,
  HTML export **10**, Blender catalogue **59** and basic footprint/filter **17**
  assertions passed. Existing native condition/group script passed.
- New native source/preset/register checks: **12**. The actual affected panel
  was captured and inspected at the default narrow width.
- [NED SQL comparison and returned galaxies](catalogue-mirrors/ned-comparison.json).
  [Native policy checks](catalogue-mirrors/native-checks.json).
  [Panel capture](catalogue-mirrors/panel.png).

Checks used disposable TEMP working/configuration folders. Initial legacy check
invocations needed their regression helper path and Blender runtime. A first
save/reopen attempt lacked an isolated image registry and its write was denied.
The successful rerun used a temporary registry and a unique fixture directory
to avoid collisions with earlier partial outputs. Main CDS recovery, arbitrary
custom tables, large-field performance and a full user GUI retrieval remain
unverified. No full suite or settled image benchmark was rerun.
