# Shader regression preflight — 21 November 2026

This pass reviewed likely shader-related test assumptions and repaired suite
wiring. **No regression entry, Blender check, full suite or package build was
executed.** Rhys requested stopping after this preflight. The previous passing
runtime evidence remains the [13 November full run](../2026-11-13/README.md)
and the focused [production lookup](../../phase6-installation/render-probe/PRODUCTION_LOOKUP.md)
and [colour refinements](../../phase6-installation/render-probe/LOOKUP_REFINEMENTS.md).
The newly wired selection is ready for review, not a new test pass.

## Likely affected checks

- `check_stage29_encoding.py`: precision, format, mode variants, packing and
  copied-scene assertions still describe the accepted behaviour. Scalar-image
  checks select source ownership or file-backed material inputs, so the internal
  lookup image should not invalidate them.
- `check_multivolume.py`, `check_components.py` and their cache/refinement checks:
  material-level inputs and existing display-control nodes remain present. The
  lookup is inside the appearance group. Scalar-image ownership assertions and
  before/after rollback resource comparisons remain appropriate.
- `check_multivolume_render.py` and `check_components_render.py`: their independent
  CPU expectations and existing tolerances remain valid for the retained fallback
  shader. Neither check establishes coverage of the new single-volume lookup.
- Region-clipping checks count temporary material nodes or use bare-material
  fixtures. The lookup's internal group nodes do not change those counts.
  Existing map/survey colour checks exercise separate materials. Scientific
  transfer expectations remain relevant because the transfer definition is
  unchanged.
- Mode-switch assertions reviewed here retain independently edited banks or
  settings other than the first-use scheme. None required changing to accommodate
  the accepted first-use inheritance rule.

No existing maintained assertion was relaxed or removed. This was a targeted
source review, not a review of every test or proof that runtime checks will pass.

## `tools/regression_manifest.json`

Added two existing, self-contained checks to the maintained background/full
selection, with mandatory `OUT/checks.json` reports:

- `production_lookup`: real-worker format/fallback transitions, full PNG16-domain
  Eevee RGB/alpha comparisons, table reuse, supported save/reopen, copied scenes,
  multivolume/components and resource disposal.
- `lookup_refinements`: changed-after-load precision colour regression, first-use
  scheme inheritance, later independent schemes, reload, separate variants and
  supported save/reopen.

Both generate tiny FITS fixtures through `work_paths` and require no retained
prototype blend. Their source and numerical tolerances are unchanged. Their
integration into the common runner has not yet been exercised.

## `docs/regression-suite/inventory.json`

The initial static audit refused to start the runner because **125 newer tools**
were missing from the inventory. Added their purposes and explicit dispositions,
preserving all earlier rows. Two are the new maintained checks. The remaining
123 are evidence/build utilities, prototype experiments, native reviews or
separately orchestrated installation checks, and are not automatically run.
This records selection boundaries, not a detailed correctness review of those
123 tools or a claim of equivalent coverage.

In particular, the old lookup follow-up checker has both a fixed LI1 project
dependency and a menu-background assertion superseded by the accepted grey
boxed menu styling. The repeated-save and independent narrow-boundary checks
also depend on fixed historical products. They remain available with their
evidence, rather than being scheduled unchanged against stale or missing inputs.

## Static validation and next action

The inventory audit passes: **576 tools**, all **293 baseline** scripts accounted
for, **178 entries from 170 distinct scripts**. Selection is **148 background**,
**29 science** or **178 full** entries. The audit parses Python syntax and checks
inventory/manifest agreement and dependency validity. The runner's `--list`
selection was checked without executing entries. Scoped whitespace checks pass.

Production source, supplied inputs, shared assets and existing test evidence were
not changed. No external runtime output was generated. Next: Rhys's decision to
start the full regression run, then address actual failures before rebuilding
Windows/Linux ZIPs. No push or publication was performed.
