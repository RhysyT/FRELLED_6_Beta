# Stage 29 — encoding and loading proposal handoff

8 November 2026. **Design discussion only. Not implemented or authorised for
implementation in this conversation.** Rhys wants to resume in a new conversation.
Read this document and `docs/CURRENT.md`, then obtain his implementation instruction
and settle the explicitly open decisions below. Do not infer agreement to the
recommendations from their inclusion here.

## Intent and preservation

Make automatic loading the prominent, useful first action for ordinary users,
while retaining full manual control of export bounds, storage format/precision,
encoding, sparse sampling and export/import projections. Retain 16-bit PNG as the
default. Defer a broad study of precision/performance, sophisticated distribution
selection and alternative signed transforms until after release.

No viewer code was changed for this handoff. Do not merge the experimental demo
into production wholesale. Its source is an isolated, ignored copy under
`work/texture-precision-demo/`; Rhys requested that the demo remain uncommitted.
Preserve his existing Roadmap/help edits. No push is authorised. Stage 29 remains
open. The axes additions and full Distance/Systemic captions are accepted at
local commits `f2c475f` and `bce7e70`.

Before implementation read `docs/BLENDER_WORKFLOW.md` and the current
[Stage 27 storage contract](../stage27/README.md). Generated images are immutable
shared assets. Saving/reuse must not relocate or delete them. Only explicitly
confirmed Project management operations may do that. Use isolated repositories,
settings and disposable output for all checks, and `saving.save_project` for
scripted saves. Never change supplied FITS data or load/generate an 8k image cube.

## Rhys's requested controls

Add **Encoding controls** to **FITS Management**, with the description:

> Set the encoding type and precision of the exported FITS image files.

Use the existing precision demo as the interaction reference:

- A storage format/precision selector. Default **16-bit PNG**. The demo choices
  are 8-bit PNG, 16-bit PNG, float32 TIFF and float32 EXR. The proposal's reference
  to the demo suggests retaining these choices, but the exact production list
  should be confirmed because broader precision investigation was deferred.
- One row containing **Half precision textures** and **Separate 2D/3D images**.
  Separate defaults **off**. Half precision should retain the current full-
  precision default, i.e. **off**.
- Separate tooltip, as supplied: `When data is exported, make a different image
  set for 2D and 3D modes, allowing for different export ranges.`
- Next row: **Linear / Logarithmic** encoding toggle, default **Logarithmic**.
- A normal placeholder help entry. Follow `docs/TechGuide.md` for help/tooltips.

Interpret "only Half precision needs to function immediately" as **application
timing**: half precision applies live to already loaded FITS scalar textures.
The format, separation and encoding controls are functional choices for later
loads/exports, rather than placeholders or reasons to rebuild immediately.
Confirm that interpretation if Rhys intended deferred functionality instead.

Half precision must also apply when textures load later, including another mode,
projection or reopened viewer. Do not change palette, control, survey or unrelated
image textures. Respect image ownership and shared datablocks. Define whether
this is per-scene or viewer-wide before mutating images shared across scenes.

Default "logarithmic" is the **manual encoding preference**. Automatic loading
chooses its encoding and must not overwrite that saved preference.

## Buttons and manual loading

Exchange the roles, positions and action colours of the current loading buttons:

- Current **Auto import** position becomes **Manual load** and performs the
  current ordinary Load data operation, with the new explicit encoding choice.
  Preserve all existing manual operations and guards.
- Current **Load data** position becomes the prominent automatic action, still
  labelled **Load data**. "Auto import" below means this workflow, not a third
  button. Keep **Quick preview**.
- Rhys supplied Manual load tooltip: `Load the data using all of the display
  settings`. Recommended wording adjustment: `Load the data using the selected
  export and display settings`, avoiding an absolute promise about every control.
- Preserve context-sensitive **Reload selected** behaviour for multi-volume work.
  Do not make a routine selected-volume reload unexpectedly reset the whole view.

Manual loading respects the Linear/Logarithmic control and selected file precision.
It must no longer infer storage encoding from the live opacity Log checkbox.
Live opacity/colour controls continue to remap existing images without re-export.
Manual settings apply when a load/export is requested, not when the controls change.

## Requested automatic policy

Statistics come from finite physical values in the **selected Display FITS file**,
not an independently selected Analysis file. Preserve existing HDU/scaling rules,
source-change checks, cancellation and validation. Keep export bounds and the
initial live display limits distinct.

For a 3D policy:

1. Check whether the file has WCS.
2. If so, find the median and standard deviation of its data distribution.
3. If the median is within one standard deviation of zero, export from zero to
   the true maximum and encode logarithmically.

Recommended precise interpretation: use a usable **celestial WCS**, rather than
the mere existence of a WCS object or pixel-coordinate defaults. Evaluate
`abs(median) <= sigma`, using finite values and population standard deviation
(`ddof=0`). Rhys confirmed retaining ordinary standard deviation and determining
the heuristic's suitability through testing. WCS is a
convenience heuristic, not proof that negative data are scientifically unwanted.

**Confirmed 3D fallback:** true min/max, with
logarithmic encoding for a strictly positive interval and linear encoding otherwise,
matching the proposed 2D rule. Rhys explicitly accepted this fallback.

For a 2D policy:

- No WCS classification.
- Export true min/max.
- Encode logarithmically only if the minimum is strictly positive.
- Encode linearly for wholly negative intervals or intervals including zero.

**Confirmed:** keep the chosen zero export bound **exactly zero**. The existing small positive
offset belongs inside the logarithmic encoding calculation, not in the saved
physical export minimum. Do not silently clip additional values by adding epsilon
to the bound. A new scale-aware epsilon or signed transform is a separate decision.

Automatic loading overrides the manual encoding toggle and manual export bounds,
but uses the chosen format/precision. Preserve the viewing mode selected when
the operation begins: 2D automatic loading must finish in 2D, not force 3D as the
current Auto import does. For separation off, the natural interpretation is to
use the automatic policy for the current mode, then share that resulting set.

## Confirmed precision warning and remaining policy details

**Known 2D failure:** the supplied NGC 2903 has a reported finite minimum near
−2.50174e14 and maximum near 120. With those bounds, the current normalized
float32 representation maps physical values 1, 2, 5, 10 and 120 all to 1.0.
True-min/max linear PNG16 is worse. Thus the proposed 2D policy does not produce
a useful display for this already tested cube. Retaining modest negative signal
is useful; retaining an enormous negative artefact in a low-precision encoding
is a different problem.

**Confirmed safeguard:** warn when distinct, meaningful values collapse to the
same encoded value because the proposed range exceeds the effective precision.
Rhys accepted this refinement to his initial suggestion of checking for values
rounding to unity. A normal maximum always maps to unity, so neither that fact
nor the routine merging of adjacent samples is sufficient reason to warn. Detect
catastrophic loss across a meaningful data/display interval, not every rounding
event. Collapse may occur at zero, unity or an interior value.

**Confirmed response:** issue a console warning and a confirmation popup offering
**Proceed** or **Cancel**. Proceed uses the stated proposed bounds/encoding without
silently changing them. Cancel retains the existing displayed data and settings.
Do not silently invent an outlier cutoff or classify finite values as invalid.
This replaces the earlier suggestion of refusing the automatic load outright.

The precise representative values, interval selection and numerical trigger must
be established and tested during implementation. No universal quality threshold
is approved here. Include integer-file quantization and the float/GPU precision
actually involved, rather than checking only float32 conversion. Check intended
requests even when compatible cached images can be reused. An intrinsically
constant percentile interval must not be mistaken for quantization collapse.
For a two-mode automatic operation, identify which candidate mode/range triggered
the warning before committing either result. A robust automatic clipping fallback
remains separate, deferred policy work.

**Ordinary sigma is outlier-sensitive:** a huge extreme value can inflate the
standard deviation and make the median-near-zero test pass easily. A robust noise
estimate such as MAD-derived sigma would be a change from the requested criterion.
Rhys prefers to assess the ordinary-sigma approach through testing. Do not
substitute a robust estimate without a later decision. Test ordinary sigma against
outlier fixtures and report the outcome. Also define handling
when the proposed zero-based interval has no positive maximum. Constant/empty
ranges should retain current explicit failure behaviour.

**Initial appearance/reset policy is not specified anew.** Current Auto import
resets appearances and composition, uses median–95th-percentile opacity limits,
and creates a single volume. State explicitly which resets remain, especially
for 2D and multi-volume/component contexts. Exporting negative 2D values makes
them recoverable, but does not by itself choose a suitable initial live range.
Avoid promising that a reset honours all existing display controls.

## Shared versus mode-specific images

Rhys's requested successful-load behaviour:

| Separate | Action | Result |
| --- | --- | --- |
| Off | Manual load | One shared set using manual settings |
| Off | Automatic Load data | One shared set, using current-mode automatic policy |
| On | Manual load | Replace/create only the current mode's set |
| On | Automatic Load data | Prepare both sets, each with its mode's automatic policy |

Mode switching prefers a valid set explicitly assigned to the target mode.
If none exists, reuse a compatible available set from the same source so the
display does not become blank. Maintain separate 2D/3D appearance banks.

Recommended edge rules, requiring confirmation where the proposal is silent:

- Per-mode assignments belong to each loaded volume/source, not just a global
  scene manifest. Multi-volume and component operations must retain their roles.
- A manual load for one mode preserves the other mode's set only when source
  identity/shape are compatible. Never fall back to a set from a previous file,
  earlier changed FITS identity or unrelated HDU.
- Turning separation on/off alone should not rebuild, delete or rebind images.
  Treat it as a pending load policy. A successful shared load replaces both modes'
  effective association with the shared result, avoiding old mode-specific sets
  unexpectedly taking precedence. Their physical assets remain intact.
- If both policies produce identical format, bounds, encoding and coverage, both
  mode slots may reference one immutable bundle. "Both sets" need not duplicate
  identical files physically.
- A two-set automatic operation is one transaction: failure/cancellation in
  either export or activation preserves the old displayed data, settings and
  assignments. Completed immutable exports may remain available for later reuse.
- Build GPU geometry/images for the active mode when needed. Merely preparing
  an inactive variant should not require keeping both full volumes resident.
- Use existing missing-image/recovery safeguards for damaged assigned sets.
  Do not silently present the wrong source or conceal missing saved references.
  Fallback availability must include packed data, not just external path checks.
- Switching modes must not silently start an export. Use the available variant
  or fallback and retain existing projection/slice readiness rules.

## Implementation map and architectural implications

This is a coherent feature, but no longer just a cosmetic button exchange.
Current `volumes` entries have one manifest/source token and separate appearance
banks. Mode-specific images require persisted variant associations and correct
decoder/material bindings, cache signatures, lazy construction and ownership.

Relevant maintained code under `FRELLED 6/viewer/`:

- `ui.py`: main buttons, display Log controls and panel registration.
- New encoding settings/panel module, following FITS Management conventions in
  `project_management.py`, `safety_limits.py`, `blender_controls.py`.
- `jobs.py`: requests currently take `log` from `props.log_scale`; Auto import
  explicitly forces linear storage. Snapshot explicit encoding/format/load policy
  per operation. Do not use demo process-global environment switches in production.
- `loading_shortcuts.py`, `fits_data.py`, `External_RenderImages.py`: statistics,
  automatic policies, resets, normalization, external image writing.
- `sampling.py`, `cache.py`, `asset_store.py`: declared encodings, validation,
  compatible coverage/reuse and immutable bundles. A manual request for a specific
  encoding must not silently select the other encoding. Preserve valid legacy
  16-bit viewers/caches without misidentifying their format or precision.
- `volumes.py`, `modes.py`, `components.py`, `geometry.py`, `shader_transfer.py`,
  `transfer.py`: effective per-mode manifests, image ownership, banks, decoder
  settings, slice/projection changes and resource cleanup.
- `shared_images.py`, `project_assets.py`, `image_repository.py`, `saving.py`,
  `image_recovery.py`: capture *both* variants as dependencies, packing even an
  inactive variant, save/reopen/copy, missing-image recovery and regeneration.
  Do not drop inactive references when modes change.
- Animation/export code: select the variant for the actual exported mode and
  persist the needed settings. Preserve existing animation and 2D preview rules.

TIFF/EXR support requires production format-aware image validation and management,
not just an exporter option. Current validators and managed-file checks explicitly
expect PNG. Record enough original request information to regenerate the correct
format/precision/encoding. The demo is a reference experiment, not a production
storage migration or a replacement for the Stage 27 contract.

## Focused acceptance checks

- Correct UI defaults, live half precision, deferred application of other settings,
  narrow/normal panel layouts and placeholder help.
- Manual encoding independent of live opacity/colour Log controls. Exact cache
  matching by format/precision/encoding. Existing PNG16 saved viewers still work.
- Usable/missing/invalid celestial WCS, median inside/outside the criterion,
  strictly positive, zero-crossing, wholly negative, constant and nonfinite data.
  Negative-only WCS and extreme outliers must not produce an invalid zero interval.
- Supplied M33 with the familiar export 0–100, live 0.0001–1, linked logarithmic
  opacity/colour and Jet. Inspect true-full-range and zero-based automatic results.
- Supplied NGC 2903 extreme-range failure/safeguard and manually chosen 0–120
  with live linear 1–10. No full-size FPS benchmark is required for this feature.
- Precision warning: ordinary maximum=1 does not trigger it, meaningful distinct
  values collapsing together do, and source-constant percentile values do not
  cause a false alarm. Console diagnostics and Proceed/Cancel behave correctly,
  including cache reuse and a two-mode request. Cancel preserves prior state.
- Shared/manual-specific/automatic-pair matrix, target missing fallback, toggling
  separation with existing sets, source changes, sparse/projection coverage,
  selected-volume replacement and component behaviour.
- Cancellation/failure during second export and activation retains old state.
- Save/reopen with different 2D/3D ranges and encodings, packing inactive sets,
  mode switching without source FITS/external images where packed data suffice,
  recovery/regeneration and Save As/Copy without asset relocation.
- Actual GPU format and numerical decode checks for each admitted format and
  half setting, plus native control/mode-switching captures. Do not claim FPS gains.

## Evidence and next conversation

Local-only evidence: [demo guide](../../../work/texture-precision-demo/README.md)
and [visual findings sanity check](../../../work/texture-precision-demo/FINDINGS_SANITY_CHECK.md).
Detailed experiment JSON/screenshots live in `%LOCALAPPDATA%/Temp/FRELLED-texture-precision-demo/`.
The demo remains usable but is intentionally not part of Git backup.

Historical explanations: `FRELLED 6/docs/COLOUR_IMAGE_REUSE.md` (range tests),
`LIVE_LOG_DISPLAY.md` (later live-log correction and precision limits),
`LOADING_SHORTCUTS.md` (original Auto import reset semantics), and
`NGC2903_MEMORY_CHECK.md` (base texture allocation and performance limits).
Earlier fixed-offset explanations are superseded by the live-log correction.

Resume prompt:

> Read AGENTS.md, docs/CURRENT.md and
> docs/phase5-developer-tools/stage29/ENCODING_AND_LOADING_HANDOFF.md. We are
> implementing the final Stage 29 encoding/loading revisions. First confirm the
> unresolved policy choices in the handoff. Preserve existing manual functions
> and Stage 27 shared-image storage. The experimental demo is local-only and
> should remain uncommitted. Do not infer additional Roadmap work or push changes.
