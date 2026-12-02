# Current handoff — projection occlusion demonstration, 2026-12-02

## Scope and next action

Rhys accepts the usefulness of all six projection modes. Unweighted Sum is the
desired behaviour. "Fit contrast to view" must be preserved. "Faint detail" was
useful in the demo but is not expected to need a separate production control.
**The revised occlusion demo is ready for review. Rhys explicitly requests no
production implementation until after testing it and explaining the desired GUI.**

The local file and its trusted reopen launcher are under
`../Beta Release Testing/P51/M33-projection/`:
`M33_Projection.blend` and `Open_M33_Projection.cmd`. The cube and controller are
embedded. The "Projection" sidebar provides six modes, per-mode black/white
levels, contrast fitting, faint-detail adjustment, greyscale/heat colours,
optional intensity cutoff, sample stride, viewport pixel size and three view
presets. The cursor is visible. Four coloured meshes provide front/inside/behind
and outside references in the initial Sky view. An opaque-occlusion toggle enables
comparison. Normal orbit/zoom and adding objects remain available. The original
P50 demo is untouched. [Current report](projection-probe/OCCLUSION.md),
[first demo](projection-probe/README.md).

**Next:** Rhys reports that occlusion appears correct. Await his production GUI instructions. Sampling,
encoding, controls and capture integration remain future work. No production viewer
file, release archive or published asset was changed for this experiment.

## Projection implementation and evidence

External authoritative sources are `tools/projection_probe.py`,
`tools/build_projection_probe.py`, `tools/check_projection_probe.py` and
`tools/check_projection_occlusion.py`.
The controller uses a GPU 3D texture with separate scalar and validity channels.
Each ray samples voxel-centre planes along its dominant voxel-coordinate axis.
Strides 1/2/4/8 skip planes on a fixed grid. The display retains the earlier M33
probe's spectral stretch of 3.75. Its selectable reference box has a visible
selection outline.

All modes ignore NaN/infinite samples and include finite negative values and
zeros by default. An entirely invalid ray is black. An optional intensity cutoff
excludes samples from both the reduction and its count. A monotonic 16-bit signed
asinh encoding retains the full finite range without losing noise-scale precision
to the large outliers. This is experimental encoding, not production PNG16 parity.
Maximum/minimum select decoded intensities. Mean divides the sample sum by the
included count. Median uses exact code ranks and averages decoded middle values
for even counts. Sum has no stride or distance weighting, and no spectral-unit
conversion at arbitrary angles. Accumulation composites the same samples with
intensity-dependent colour/opacity, rather than reproducing production plane
stacks exactly.

The revised delivery passes 223 base checks, 265 occlusion/launcher checks and nine
fresh-process reopen checks in native Windows Blender. NumPy reductions cover axial/reversed, oblique,
perspective, sparse and cutoff rays, negative/zero values, odd/even medians and
all-invalid inputs. M33 sky/oblique/opposite/sparse cases agree within the stated
tolerance. Valid counts agree exactly. Controls, contrast retention, fitting,
teardown/restart, saving through `viewer.saving.save_project`, embedded-source
identity and supplied FITS preservation are checked. Actual mesh tests cover
unmaterialled meshes, movement, geometry edits and transparent exclusion. Counts
agree exactly. All six modes were inspected with reference objects in sky/oblique
views. The actual command file opened the intended blend and embedded controller.
No task-owned Blender process remains.

The first probe hid the cursor and painted an opaque full-screen image. The
revised composition allows the native scene through dark pixels while retaining
the original appearance on black. A separate bounded mesh-depth pass terminates
each ray at the nearest recognised opaque surface. Every mode and contrast fitting
uses only foreground samples. This is demo code, with display-space composition,
not a claim of exact production mixed-colour parity. Transparent sorting and
overlays over bright data remain limitations.

The later no-extra-arguments launch test reproduced the installed FRELLED extension
replacing the demo with its empty layout. The command file now runs a companion
`projection_session.py` before loading the blend, disabling FRELLED for that process
only. Enabled-extension and unrelated preferences remain saved unchanged. Tests
with and without FRELLED enabled retain M33. The P51 blend was not rebuilt.
Rhys has deprioritised further launcher work.

Paired RTX 2060 timing measurements add about 0.2–0.4 ms to Maximum projection in
this small scene (roughly 25–35% of the projection stage, not total viewport FPS).
Cached depth drawing is about 0.4–0.5 ms, while rebuilding the reference mesh batches
is about 19 ms. No larger cube was tested. [Cost and launcher follow-up](projection-probe/COST_AND_LAUNCHER.md).

Median needs sixteen additional ray passes and was appreciably slower in the
small captures. Sum brightness depends on direction and sampling. Noise and
channel patterns are conspicuous in median/minimum. Nearest-neighbour boundaries
and changes of sampling axis can cause discontinuities. The probe is viewport-only:
F12 and FRELLED figure/animation exports do not include it. No production, Linux,
large-cube or mixed-scene performance claim follows from these checks.

## Release and preceding local work

The public limited beta remains
[v6.0.0-beta.20261201.2](https://github.com/RhysyT/FRELLED_6_Beta/releases/tag/v6.0.0-beta.20261201.2).
Its application checkpoint is `dd4796e0be38a430c8e385d4ade7bf21924dc6d9`.
The documentation-only correction is `c47b010`.
[Release report](stage49-public-release/README.md),
[manual correction](stage49-public-release/MANUAL_CORRECTION.md).
The [online manual](https://rhysyt.github.io/FRELLED_6_Beta/) is live on GitHub
Pages. Rhys confirms the preceding native Linux direct-install ZIP works on
Gallifrey. Broader platforms and Read the Docs remain separate assignments.

Local Help additions remain local, without a ZIP rebuild, release update or push.
`viewer/help_menu.py` adds the requested entries/tooltips, keeps "Open FRELLED
interface" last and preserves unsaved-work confirmation. Twenty focused native
checks and menu/dialog inspection are retained in the
[local Help report](local-help-menu/README.md). A source-viewer restart imports
the new menu module. The [preceding handoff](CURRENT_ARCHIVE_2026-12-02_PRE_PROJECTION.md)
preserves release inventories, earlier checks and feedback details.

## Continuing constraints

Development remains on `phase3-project-assets`. Phase 5 is accepted at
`phase-5-complete`. Main retains Phase 2. The public beta repository is the sole
origin. The archived private backup must receive no pushes, and this experiment
does not authorise a push. [Git scope](LOCAL_GIT.md).

Eevee remains the default and production Direct GPU optional. Its accepted
clipping/capture scope and transparent-ordering, cursor and mesh limitations
remain in [Stage 39C](stage39-direct-gpu/RESULT_39C.md). Existing scientific,
spectral and query behaviour is unchanged by the probe. Preserve selection and
outlines, supplied FITS, immutable shared PNGs and project assets.
[Storage](phase5-developer-tools/stage27/README.md).

Disposable outputs use `viewer/work_paths.py`. This job overrides the root with
the short `../Beta Release Testing/P51/` directory. Only its isolated config is
written. The longest delivery filename path is 104 characters. The established
Blender installation and normal preferences are preserved.
