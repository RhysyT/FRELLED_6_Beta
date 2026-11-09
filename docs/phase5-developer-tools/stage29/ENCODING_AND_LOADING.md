# Stage 29 — encoding and loading

Implemented 8 November 2026. Ready for Rhys's review after the checks below.
The [preceding design handoff](ENCODING_AND_LOADING_HANDOFF.md) is historical.
Rhys approved all four formats, scene-specific live half precision and automatic
resets that preserve the selected 2D/3D mode. During implementation he replaced
ordinary standard deviation with Gaussian-equivalent MAD sigma and requested
moving “Reload selected” into the Multi-volume panel.

## User controls and loading

“Encoding controls” in “FITS Management” provides 8-bit PNG, 16-bit PNG (default),
32-bit float TIFF and 32-bit float EXR. “Half precision textures” and “Separate
2D/3D images” default off. The manual encoding preference defaults to
“Logarithmic”. Half precision applies immediately to FITS scalar textures and
also to later loads, slices and modes. Other choices apply on the next load/export.
Palette, control and unrelated map textures are excluded. Copied scenes isolate
their scalar bindings and generated geometry when precision differs. The new
help page is deliberately a placeholder. Rhys's existing help was preserved.

Main “Manual load” uses the GUI export and display settings. “Load data” is the
prominent automatic action. “Quick preview” retains its projection/sampling
behaviour. “Reload selected” now appears in Multi-volume for multiple independent
volumes and retains its manual selected-volume operation. Main buttons therefore
keep consistent meanings. Narrow panels wrap encoding captions and put the main
loading buttons on two rows. Normal-width layouts retain the adjacent buttons.

Manual storage encoding is independent of the live opacity/colour Log controls.
An explicit manual request cannot substitute a different file precision or
linear/logarithmic encoding from cache. Live remapping still needs no re-export.
Manual limits are retained where they fit within the new exported range. The
existing display bounds constrain limits outside that range.

Automatic loading uses finite physical samples from the selected Display FITS
file and the existing HDU/scaling selection. It preserves the starting viewing
mode, resets appearance and composition to the established defaults and uses
median–95th-percentile initial opacity limits. It replaces a multi-volume or
component composition with one volume. The manual encoding preference is retained.

- 2D exports true min/max and uses logarithmic encoding only for a strictly
  positive minimum.
- 3D uses a usable celestial WCS and `abs(median) <= sigma`, where
  `sigma = 1.482602218505602 * median(abs(data - median(data)))`. If these pass
  and the maximum is positive, it exports exactly zero to the true maximum with
  logarithmic encoding. Otherwise it uses the 2D sign-based policy.
- The accepted `1e-10` offset stays inside the logarithmic calculation. The saved
  zero bound remains exactly zero. Constant and wholly nonfinite cubes fail
  explicitly. A nonpositive maximum uses the valid fallback, rather than an
  inverted zero-based interval.

## Precision safeguard

Before automatic exports **or cache reuse**, test the nonconstant 5th–95th
percentile interval and the proposed initial median–95th-percentile opacity
interval, intersected with the export bounds. Test integer file quantization,
float32 file precision, the selected GPU precision and float32 normalized linear
decoding. Complete collapse of either interval produces console diagnostics and
a native “Proceed”/“Cancel” dialog naming the affected candidate mode and interval.
Proceed retains the proposed settings. Cancel preserves the preceding display and
GUI settings. A paired operation checks both candidates before exporting either.
Normal maxima mapping to unity and intrinsically constant intervals do not warn.

This is a guard against catastrophic loss, not a universal quality threshold.
Partial degradation, rare features outside the representative intervals and all
possible GPU/shader implementations are not covered. No automatic outlier cutoff,
source modification or alternative signed transform was introduced.

The supplied NGC 2903 has **one** voxel at −250173758373888 among 137256823 finite
voxels, at zero-based array `(z,y,x)=(85,852,17)`. The next-smallest value is
−49.7440986633. Median: 0.0167373214. Ordinary sigma: 21353780799.2. MAD sigma:
1.17269765938. Both classify this particular median as near zero, but the new
outlier fixture verifies a case where only inflated ordinary sigma would pass.
NGC 2903's true-range 2D encoding warns in all four formats. Its zero-based
logarithmic 3D candidate does not collapse the checked intervals.

## Image associations and storage

Each volume retains explicit 2D/3D manifest associations alongside the active
manifest and its separate appearance banks. With separation off, either load
replaces both associations with one shared result. With separation on, a manual
load changes the current mode only. An automatic load prepares both mode policies
before activation. Identical candidates can share one immutable bundle.

An absent target association falls back to the available current-source set.
Changed FITS identity, shape or HDU discards incompatible associations. A damaged
assigned set uses the existing recovery route rather than displaying another
source. Mode switching starts no export. Multi-volume coverage must align.
Preview restoration also retains the declared format and updates companion
associations to the resolved common coverage.

Inactive associations participate in saved dependencies, packing, Save As/Copy,
path remapping and recovery. Regeneration retains format and encoding. Changed
sources spanning several sets require a full volume reload to prevent mixing
source identities. Managed-file validation, inspection and guarded storage
operations accept the declared PNG/TIFF/EXR format. Existing valid PNG16 viewers
and known legacy exporters remain supported. The Stage 27 shared-image contract
is retained: ordinary loads/saves never delete or relocate previous shared assets.

Two-mode exports and activation are staged. Failure/cancellation preserves the
preceding scene and associations, while completed immutable exports remain reusable.
Animation snapshots retain file precision and explicit export encoding separately
from live Log controls. Existing animation packages without these fields retain
their saved encoding when a new transient export is necessary.

## Implementation

New modules: `encoding_controls.py`, `scalar_encoding.py`, `image_variants.py`.
Loading uses `jobs.py`, `loading_shortcuts.py`, `fits_data.py` and the external
worker. Float image I/O uses the existing installed OpenImageIO dependency.
Format validation lives in `sampling.py`, `cache.py` and
`image_repository.py`. Volume/mode bindings and saved references remain in their
existing modules. `animation_setup.py`, `animation_frames.py` and the recipe's
reuse test retain the new export preferences.

## Validation

The maintained tools are `check_stage29_encoding.py`,
`check_stage29_encoding_science.py` and `review_stage29_encoding.py`.

- [Integration](encoding-evidence/integration.json),
  [science and supplied-cube audit](encoding-evidence/science.json),
  [storage](encoding-evidence/storage.json),
  [management](encoding-evidence/management.json).
- [Components](encoding-evidence/components.json),
  [loading shortcuts](encoding-evidence/loading-shortcuts.json),
  [preview](encoding-evidence/preview.json),
  [M33 render](encoding-evidence/live-log-renders.json) and
  [unquantized transfer](encoding-evidence/live-log-unquantized.json).
- [Full native GPU/view checks](encoding-evidence/gpu-and-views.json) and
  [final layout-only checks](encoding-evidence/gui.json).
- Inspected final [normal panel](encoding-evidence/encoding-normal.png),
  [narrow panel](encoding-evidence/encoding-narrow.png),
  [main buttons](encoding-evidence/main-loading-buttons.png),
  [Multi-volume reload](encoding-evidence/multi-volume-reload.png) and
  [precision warning](encoding-evidence/precision-warning.png).
- Inspected supplied [M33 3D](encoding-evidence/manual-M33.png)/
  [2D](encoding-evidence/slice-M33.png) and
  [NGC 2903 3D](encoding-evidence/manual-NGC2903_CO_21_p2_SN.png)/
  [2D](encoding-evidence/slice-NGC2903_CO_21_p2_SN.png).

The focused integration run passed 92 assertions covering all four real-worker
formats, independent decoded pixels, manual encoding/cache matching, live half
precision, both mode policies, paired export/activation rollback, explicit warning
cancel/proceed/cache reuse, source changes, fallback, selected reload, component
reset, all-format regeneration, packing both variants, Save As/Copy, reopening
without FITS/external images, empty linked scenes and linked/Full Copy scene
ownership and precision.

The standalone science run passed 18 checks, including usable/missing/invalid
celestial WCS, selected HDU, physical scaling, MAD/outlier decisions and supplied
M33/NGC 2903 statistics. Stage 27 storage passed 17 assertions and management
passed 106. Component, loading-shortcut and 55 Stage 29 preview regressions passed.
The M33 live-log numerical/Eevee regression passed.

Native GPU readback passed all eight format/precision combinations. On this
installation PNG8 used R8. PNG16 and TIFF32 used R32F or R16F. EXR32 used RGBA32F
or RGBA16F despite its one-channel file representation. Maximum texture readback
differences were within the tested full/half precision tolerances. Native manual
M33 0–100/logarithmic (live 0.0001–1) and NGC 2903 0–120/linear (live 1–10) were
captured in 3D with sparse XY coverage. The 2D captures exercise slice bindings
and retain their independent appearance banks, rather than copying the 3D limits
or colour scheme. No FPS improvement is claimed.

Iterations caught and corrected the initial manual-load reset path, a missing
new-viewer transfer marker on reopen, companion preview associations, and the
warning dialog's initial region-less draw context. Native layout checks exposed
truncated captions and used actual sidebar expansion for the reload capture.
The final layout run had no Python draw errors. Its 509/301-pixel panels and the
actual Proceed/Cancel dialog were inspected. Later layout-only checks did not
repeat the already passed GPU probes and supplied-cube exports.

All generated data, repositories, management settings and Blender configurations
were isolated under TEMP through `work_paths`. No supplied FITS, normal preferences,
durable user repository, protected reference or experimental demo was changed.
The full suite, complete animation export, large multi-volume workloads and other
GPU/platform combinations were not exercised. Live survey verification remains
deferred. Stage 29 awaits Rhys's review.

## Review follow-up — 9 November 2026

Rhys tested the available FITS files across modes, encoding choices, automatic/
manual loads and shared/separate sets, reporting broadly expected behaviour.
He identified visible quantization after a fresh 2D automatic M33 load. This
uses linear −107.394653 to 162.925415 bounds, unlike the zero-based logarithmic
3D load retained on a simple mode switch. One PNG16 step is 0.00412482, and only
codes 26036/26037 span the initial 0.0000193357–0.00418839 display interval.
The complete-collapse warning does not trigger for those two distinct codes.

Rhys explicitly chose to retain the current 2D policy because negative values
are useful in 2D. Only the “Load data” tooltip was extended with his wording:
“Usually gives better results when run in 3D mode.” No loading, encoding or
warning policy was changed. He will explain the details in the help file and
raise the smaller issues later. The tooltip edit was syntax/whitespace checked.
No Blender or numerical rerun was needed for this string-only change.
