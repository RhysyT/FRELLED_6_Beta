# M33 line-of-sight projection experiment

2 December 2026. **First demonstration accepted for usefulness.**
No production viewer source, release package or published asset was changed.
The [revised occlusion demo](OCCLUSION.md) supersedes this first file for the next
review. The original P50 demonstration and its evidence remain preserved below.

## Opening and comparison

The local demonstration is in `../Beta Release Testing/P50/M33-projection/`,
relative to the checkout root. To open it, use `Open_M33_Projection.cmd` in that
directory. It selects the established Blender 5.2 installation, with
`FRELLED_BLENDER` available as an override. The launcher enables trusted scripts
for this opening. The blend contains its controller, encoded cube and validity mask.

The "Projection" sidebar offers Accumulation, Maximum, Sum, Mean, Median and
Minimum. Orbit and zoom work normally. "Sky", "Side" and "Oblique" supply
repeatable starting views. Each mode retains its own black/white levels.
"Faint detail" brightens weak features. "Fit contrast to view" estimates limits
from the central 98 percent of valid projected values, except for Accumulation,
whose contrast acts on the individual samples. Greyscale and heat colours are
available. "Sample every" selects strides 1, 2, 4 or 8, and "Viewport pixel size"
selects 1, 2 or 4. "Pause drawing" suspends the probe.

All finite values, including negative values and zero, are included initially.
NaN and positive/negative infinity are ignored. Rays without included samples
are black. "Apply intensity cutoff" optionally excludes values below the
specified cutoff, including from the mean and median sample counts.

## Implementation and interpretation

Authoritative external sources:

- [Controller and GPU shader](../../tools/projection_probe.py).
- [Demo builder](../../tools/build_projection_probe.py).
- [Native checks and independent numerical oracle](../../tools/check_projection_probe.py).

This is a new ray reduction experiment, independent of production's three
switching plane stacks. A GPU 3D texture holds encoded scalar codes and a
separate validity mask. For each viewing ray, nearest-voxel samples are taken
at voxel-centre planes along the dominant voxel-coordinate axis. Sparse sampling
skips planes on a fixed grid. The spectral display stretch is 3.75, matching the
previous M33 diagnostic. A selectable reference box retains an orange selection
outline above the custom image.

M33 contains 5,633,920 finite and 846,080 invalid voxels. Its finite range also
contains substantial positive and negative outliers. A monotonic signed asinh
encoding over the entire finite range retains those values while preserving
small noise values. Codes are 16-bit integers, stored exactly in an RG32F GPU
texture. This is a probe encoding, not a claim of production PNG16 parity.
The measured maximum absolute encoding error is about 0.021 at large values.
For source intensities with absolute value below 0.01, it is below 0.000002.
[Build record](evidence/build.json).

Maximum and minimum select decoded intensities. Mean divides the decoded
sample sum by the included count. Median uses sixteen binary rank-search passes
over the codes, then decodes and averages the two central intensities for even
counts. It does not average encoded values. Sum adds decoded samples, without
stride compensation, distance weighting or spectral-unit conversion. It is a
sample sum, not a calibrated physical integral at arbitrary angles.

Accumulation composites the same samples front to back. Normalised intensity
controls both colour and opacity, with "Maximum opacity" setting the per-sample
opacity limit. This provides a familiar accumulation reference. It is not an
exact production Direct GPU/Eevee comparison because its sampling and transfer
are deliberately controlled alongside the other five modes.

Mean, median and minimum can be dominated by noise and channel patterns. Sum
changes brightness with viewing direction and sample stride. Switching the
dominant sampling axis and skipping planes can produce small discontinuities.
Nearest-neighbour sampling is discontinuous at voxel boundaries. These are
behaviours for assessment, rather than grounds for silently excluding valid
negative or faint values.

The experiment is viewport-only. Blender F12 and FRELLED figure/animation exports
do not capture it. No mixed-scene occlusion, scientific export, other dataset,
Linux or large-cube performance validation was performed.

## Validation actually run

The delivery file passes **223 native Windows Blender checks** and **six fresh
process reopen checks**. [Native results](evidence/checks.json),
[reopen results](evidence/reopen.json).

The independent NumPy oracle enumerates intersected planes and reduces decoded
intensities. Cases cover positive and reversed axial rays, oblique and perspective
rays, sparse strides, intensity cutoffs, finite negative-only columns, valid
zeros, odd/even medians, invalid samples and entirely invalid volumes. M33 checks
cover sky, oblique, opposite and sparse/cutoff views. Counts agree exactly.
The largest absolute decoded reduction discrepancy in the tested rays is about
0.000043, from the synthetic sum. The accumulation formula has a separate
signed/invalid numerical reference.

Saved-file checks exercise all six modes, contrast retention, cutoff/sampling
settings, fitting contrast, GPU drawing without a runtime error, teardown,
re-registration and saving a copy through `viewer.saving.save_project`. A fresh
Blender process reopens that copy, restores its mode/contrast, checks embedded
source identity and cube validity, and confirms the supplied FITS SHA-256 is
unchanged. Preference autosaving is disabled. The isolated preferences are under
`P50/config/`. No task-owned Blender process remains.

The sky and oblique comparison sheets and native sidebar screenshot were
visually inspected. At 400 × 326 pixels, single captures including GPU readback
took roughly 6–13 ms for the five simpler modes and 45–62 ms for median. These
are illustrative capture costs, not interactive FPS measurements or a benchmark
on Rhys's Linux system.

![Sky comparison](evidence/sky-comparison.png)

![Oblique comparison](evidence/oblique-comparison.png)

[Native viewport and controls](evidence/viewport.png).

The initial build stalled on one multi-megabyte Blender Text line. Splitting
the base64 payload into short lines resolved this. An early reversed-view test
placed rays exactly on voxel faces. CPU and GPU rounding selected neighbouring
voxels there. The general oracle views now avoid that ambiguous boundary while
the special-column fixture checks exact voxel-centre rays. The final native
run exits without the earlier test-harness GPU-resource warning.

**Next action:** Rhys assesses the revised occlusion demo, then supplies production
GUI instructions. Unweighted Sum and "Fit contrast to view" are accepted decisions.
Production implementation remains explicitly deferred.
