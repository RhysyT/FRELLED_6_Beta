# Current handoff — Phase 6 Stage 29 remaining refinements, 2026-11-09

## Scope and next action

The [repository inspection/deletion follow-up](phase5-developer-tools/stage29/REPOSITORY_INSPECTION.md)
is accepted by Rhys after testing his repository of over 1.4 GB. Explicit inspection greys FRELLED controls with
“Retrieving files...” and returns its popup to the requesting scene/window,
including an empty viewer. Confirmed deletion runs off the UI thread with a
disabled browser and “Deleting files...”, then refreshes the list and controls.
Popup layout refreshes are scoped to the operator's lifetime. Resetting the
active index avoids stale positions. All 23 mixed-format fixture sets were
listed beyond the eight-row viewport. Malformed metadata is now reported per
directory without hiding later valid sets. Deletion wording identifies exported
PNG/TIFF/EXR sets created from FITS data. Checks and limitations are in the report.
Next action: Rhys will start a new conversation for the remaining small Stage 29
issues. Await that bounded scope. Do not reopen accepted encoding or repository work.

Rhys broadly verified the [encoding/loading revisions](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md)
with the available FITS files and deferred advanced display/encoding work until
after release.
Rhys approved all four image formats and live per-scene half precision. He
replaced ordinary sigma with Gaussian-equivalent MAD sigma and moved
“Reload selected” into Multi-volume. The
[preceding design handoff](phase5-developer-tools/stage29/ENCODING_AND_LOADING_HANDOFF.md)
is historical, including its former ordinary-sigma recommendation.

“Load data” automatically chooses export bounds/encoding, resets the established
appearance/composition defaults and initial median–95th-percentile opacity
limits, and preserves the starting 2D/3D mode. “Manual load” uses the GUI settings.
The manual encoding preference remains independent of live Log controls and of
automatic decisions. “Quick preview” and selected-volume reload retain their roles.

Encoding controls default to 16-bit PNG, logarithmic manual encoding, full texture
precision and shared 2D/3D images. Other choices are PNG8, float32 TIFF and float32
EXR. Half precision applies live and to later textures. Other settings apply on
load/export. Separate manual loads replace the current mode's association only.
Separate automatic loads prepare both mode policies in one staged operation.
Inactive variants remain saved dependencies and can be packed or recovered.
Shared loads replace both associations. Mode changes start no export.

Automatic 3D uses a usable celestial WCS and `abs(median) <= 1.4826 * MAD` to
select exactly zero to the positive maximum with logarithmic encoding. Otherwise,
and for 2D, it uses true min/max and logarithmic encoding only for a strictly
positive minimum. The internal log offset does not alter saved physical bounds.
Full collapse of a nonconstant representative percentile/display interval at the
chosen file/GPU precision prompts console diagnostics and “Proceed”/“Cancel”,
including cache reuse and both candidates of a paired operation. This is a
catastrophic-loss guard, not a general quality threshold or an outlier cutoff.

Rhys retained signed true-range 2D loading despite M33's two-code PNG16 display
interval. Switching from a 3D load retains its finer logarithmic encoding.
The tooltip notes that “Load data” usually gives better results in 3D. Rhys owns
the explanatory help. Warning and encoding policies remain as implemented.

The NGC 2903 extreme is one voxel, followed by a second-lowest value of −49.744.
MAD sigma is 1.173 versus ordinary sigma 2.14e10. Its true-range 2D candidate
warns in all formats, including float32. Its zero-based logarithmic 3D candidate
retains distinctions in the checked intervals. Source FITS values were untouched.

Encoding validation: 92 integration assertions, 18 science checks, eight GPU
combinations, 55 previews and related storage/component/loading/M33 regressions
passed. See its report for native captures, scene-copy and saved-variant checks.
No full-suite, FPS or complete animation-export claim is made. New encoding help
is a placeholder. The precision demo remains local-only and uncommitted.

Stage 29 remains open pending Rhys's review. Live survey verification remains
deferred until CDS connectivity returns. No additional survey fallback or other
Roadmap implementation is authorised. Branch: `phase3-project-assets`. No push
is authorised. Preserve Rhys's Project management/Region mapping help and
Roadmap contents. Existing Roadmap edits may be committed unchanged.

## Accepted Stage 29 work

[Axes offsets](phase5-developer-tools/stage29/OFFSET_AXES.md): main “Sky coordinates”
adds “Physical” and “Angular offset”. Region WCS adds “Offset”. Physical axes use
the Analysis cube/region centre and saved Distance/Systemic controls. Angular units
are automatic. Redraw applies parameter changes. Main/region settings remain
independent. Accepted: 72 new checks, physical/region regressions and native narrow
panel captures. Full Distance/Systemic captions are accepted.

[Legacy region import](phase5-developer-tools/stage29/LEGACY_REGIONS.md): filename
prefixes detect BlenderMask/WCSMask. LegacyWorld converts optical km/s through
Analysis WCS, using a 5×5-pixel sky box. Stretch applies once. Current format and
transaction rules remain. Accepted: 98 assertions, native checks and Rhys's
actual-data verification. Large catalogues remain unbenchmarked. Rhys owns the
remaining region-import help wording.

[Colour controls](phase5-developer-tools/stage29/COLOURS.md) save eligible Reverse/
survey Invert settings and propagate them to bars, history and snapshots. Rhys
verified reversal apart from unavailable live surveys. The
[mirror/layout follow-up](phase5-developer-tools/stage29/SURVEY_MIRRORS_AND_LAYOUT.md)
tries two CDS hosts, identifies failures and fits wide/narrow colour rows. Both
hosts timed out locally. Survey animation export remains unverified.

[Renzograms](phase5-developer-tools/stage29/RENZOGRAMS.md) use one mesh per region,
filter original channel indices in 2D XY and retain contours in other projections.
Query HTML sorts names without case sensitivity. Accepted: 252 assertions and
native/M33 checks.

[Analysis/sparse decisions](phase5-developer-tools/stage29/ANALYSIS_AND_SPARSE.md)
and [flux/voxel limits](phase5-developer-tools/stage29/FLUX_POPUP_AND_VOXEL_LIMIT.md)
retain nth-slice sampling, improve spectrum lower padding, permit selected
isosurface flux thresholds and provide independent saved point-cloud limits.
Accepted numerical/native/export checks are retained in those reports.
[First-batch refinements](phase5-developer-tools/stage29/README.md) retain per-scene
particle directory memory, central 2D preview, cached 3D preview restoration and
paired component reordering.

## Retained contracts and limitations

[Stage 28 component controls](phase5-developer-tools/stage28/README.md) preserve
visibility/selectability, GPU particles/vectors, generated maps and all scene
cameras. Stage 27 [shared image storage](phase5-developer-tools/stage27/README.md)
retains immutable central/project assets. Save As/Copy share image references.
Only explicitly confirmed management actions may relocate/delete shared sets.
Packed display can work without FITS, which analysis and new exports still need.
External moves and live cross-instance recovery remain limitations.

[Blender controls](phase5-developer-tools/stage27/BLENDER_CONTROLS.md),
[console safeguards](phase5-developer-tools/stage27/CONSOLE_FIXES.md) and
[SIMBAD mirrors](phase5-developer-tools/stage27/SIMBAD_MIRRORS.md) retain their
accepted session behaviour. NED mirrors/name lookup remain deferred. Phase 4 is
accepted at `phase-4-complete`; `main` retains Phase 2. Earlier implementation
links remain in [the Stage 28 archive](CURRENT_ARCHIVE_2026-11-06_STAGE28.md) and
[Phase 4 handoff](CURRENT_ARCHIVE_2026-11-03_PHASE4.md).

Particle-image occlusion, regional-vector animation/export ownership, broader GPU
coverage and release dependency bundling remain unresolved. Use `work_paths` for
disposable outputs. Checks used isolated TEMP settings, repositories and Blender
configurations. Preserve supplied FITS, protected legacy sources, earlier evidence,
normal user preferences and durable project/image assets.
