# Regression-suite review and validation — 26 October 2026

The [suite guide](../REGRESSION_SUITE.md) gives commands, environment requirements,
coverage and limitations. [inventory.json](inventory.json) records the decision
for every baseline/current tool. The inventory audit verifies that no script is
missing from that review and that the maintained selection matches the manifest.

The tables and full-profile results below describe the restored selection before
Stage 22. The [current guide](../REGRESSION_SUITE.md) lists the maintained selection.
The [12 November run](2026-11-12/README.md) records the initial failures and follow-ups.
The [13 November repeat](2026-11-13/README.md) passed all 173 maintained entries
and 24 separate browser assertions after those corrections.
[Stage 22 validation](../phase4-particles/stage22/README.md) records its
two additions, the Stage 19 placeholder assertion adaptation, and focused reruns.
The original consolidated script hashes are historical where those files changed.

## Review outcome

| Disposition | Phase 2 baseline | All current tools |
| --- | ---: | ---: |
| Maintained distinct scripts | 82 | 117 |
| Superseded contract | 27 | 28 |
| Duplicate wrapper/probe | 7 | 10 |
| Historical experiment/benchmark | 47 | 57 |
| Historical audit/utility | 26 | 26 |
| Live service | 22 | 22 |
| Unavailable reference | 3 | 3 |
| Valuable deferred check | 9 | 9 |
| Specialised deferred GUI review | 69 | 97 |
| Environment diagnostic | 1 | 1 |
| Suite/specialised launcher support | 0 | 5 |
| **Total** | **293** | **375** |

The manifest has 118 entries: 108 background/scientific entries and ten additional
GPU/animation entries. One script has separate initial-state and reopen entries.
These are script invocations, not a claim of 118 individual assertions.

This selection restores independent numerical checks, actual worker paths,
multi-volume/component compositing, project lifecycle, scientific products and
current figure/particle functionality. Excluded scripts remain preserved. A
valuable deferred check is explicitly distinguished from an obsolete check.

## Validation

- **Full profile: 118 passed, zero failed or blocked.**
  [Full run](full-run.json), original outputs in
  `../User Stuff/Testing/Runs/de096d468920/`.
- Screenshot inspection then found startup dialogs obscuring the GUI captures.
  The runner now bootstraps preferences only in its asserted isolated config and
  enables startup scripts for trusted GUI test projects. All four GUI entries,
  their prerequisites and the runner checks were rerun: **8 passed, zero failed
  or blocked**. [GUI recheck](gui-recheck.json), original outputs in
  `../User Stuff/Testing/Runs/edac2d3e196a/`.
- [Consolidated validation](validation.json) selects the latest passing result
  for each of the 118 entries. Every tested script's SHA-256 matches its current
  file. The full run predates the final GUI-launcher correction; the focused
  recheck verifies that correction. These are not presented as one execution.
- The 293-baseline/375-current inventory audit passed. All new documentation links
  resolved, and task-file whitespace checks passed. The user's pre-existing
  Roadmap changes are outside these checks and this commit.

There are no unresolved failures among maintained entries. Historical failed
migration runs remain documented separately. The exclusions below remain real
coverage gaps, rather than skipped entries being counted as passes.

118 per-entry JSON reports are retained in `reports/`, alongside the aggregate
run records. Raw logs and complete generated projects remain in Testing. Visual
inspection covered [annotation types](annotation-types.png), the unobscured
[SPH radial profile](sph-radial-profile.png), [figure export](figure-export.png),
a [camera animation frame](camera-frame.png) and a
[template JPEG frame](template-frame.jpg). The maps/overlays were visible and
startup dialogs were absent in the corrected captures. This was a bounded image
review, not a new publication-layout or comprehensive interaction audit.

## Test adaptations and diagnosed failures

Most migrations change only input/output paths, initial project selection and
scripted saves. Older tests now share a fresh run layout instead of requiring
missing saved blends or writing into retained evidence. A generated sparse M33
viewer supplies the voxel/heightfield and applicable navigation fixtures.

Substantive adaptations were checked against the current implementation and
accepted later tests:

- Live logarithmic display uses the live range's offset. The stored export
  offset is used only to decode logarithmic PNGs. Independent expected arrays
  retain the original numerical tolerance.
- Unit-voxel geometry supersedes early centred 0.01-unit meshes. Current
  projection/channel tests and fresh single/multi-volume fixtures cover it.
- Project-owned immutable bundles replace old shared cache folders and standalone
  request files. Save/reopen checks use the production project saver. Test
  fixtures select a project before operations that now require one.
- Map positions survive later product creation/deletion and rescale from their
  actual translated positions. Tests no longer demand automatic gap-closing
  restacking. Region visibility follows slice intersections in 2D.
- Marker imports require a selected region. The restored query test explicitly
  checks cursor-import rejection, then verifies actual region-owned markers.
  Region text sizing and Select's temporary axes unlock follow current controls.
- Renzograms use the accepted opaque materials. Native help and implemented UI
  replace old fixed page counts, placeholder prose and panel-scaffold snapshots.
- Stage 10b's older slider assertions conflicted with the later remembered-minimum
  contract. Maximum dragging remains unrestricted, inverted typed minima establish
  a remembered floor, and resetting clears it. The later minimum-range test still
  exercises independent modes, save/reopen and reset.
- The SPH framebuffer probe now targets the intended window region and defers
  capture while view matrices settle. Its maintained entry opens the current
  template at a known window size. Radial/profile/depth checks remain numerical.
- Parallel export compares serial and parallel output with expected oriented
  pixels, replacing a missing prototype-exporter dependency. Windows console-host
  churn is not treated as an extra scientific Python worker; executable identities,
  job limits, cancellation and owner-exit cleanup are checked separately.

The Stage 16 FITS-template check inherited the editable example's explicit
`C:\My Project\Movies\MyAnimation.png` value while asserting the default project
destination. This was a test-fixture error. The test now explicitly sets
`OUTPUT_FILE = None`, selecting its fresh project folder. Three JPEG frames from
the earlier run were identified by exact path, size and UTC timestamp and removed.
No directories or other files there were removed. The example source was unchanged.
The corrected template and Stage 10b checks passed with their prerequisites (4/4)
in `Testing/Runs/d716e36a6436` before the final full run. Multi-volume/component
compositing and ASCII flux export passed with prerequisites (6/6) in
`Testing/Runs/a71d1714927f`.

## Confirmed production fix

The only production-code change is in
[`spectrum_job.publish_science`](../../FRELLED%206/viewer/spectrum_job.py).
A valid 255-character product path became too long when the publication code
appended `.publish` to its temporary hard-link name. The restored project-folder
worker test exposed the failure. Short indexed `.publish-N` names avoid that
unnecessary path expansion, retaining the existing publication/backup behaviour.

`check_spectrum_publication_paths.py` constructs that near-limit path and checks
initial publication, replacement bytes and consumption of temporary links. The
existing spectrum failure/recovery tests continue to cover other publication
paths. This fix does not promise arbitrary Windows path lengths.

## Preservation and remaining gaps

Historical benchmarks/prototypes, exported legacy source, pinned reference logs,
supplied FITS data, normal preferences and the maintained template are preserved.
New products use the established Testing tree. A final Git audit checks that
production changes are limited to the publication fix and that retained evidence
and protected files have no changes. Rhys's pre-existing Roadmap edits remain
separate and are not included in this task's commit. No push is authorised.

Remaining gaps are listed individually in the inventory and summarised in the
suite guide: original Virgo reference data, live providers, genuine old-blend
adoption, some axis/activation/shutdown/native-clip paths, a full NGC2903 display
import, specialised GUI/input reviews, other GPUs, real SPH/FITS interleaving and
long playback. Passing this suite does not establish those untested behaviours.

The interrupted investigation's unsuccessful runs are retained under Testing and
summarised in the [shutdown handoff](../REGRESSION_HANDOFF_2026-10-26.md). They
explain test migration failures and are not combined into a misleading total of
successful assertions. Use the full-run and focused-recheck records above for
validation of this task.
