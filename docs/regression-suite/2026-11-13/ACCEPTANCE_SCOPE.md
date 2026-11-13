# Testing scope clarified by Rhys — 13 November 2026

These decisions follow the [clean 173-entry full run](README.md) and supersede
older descriptions of excluded tests as outstanding acceptance work. They do
not change the recorded coverage or claim that excluded checks were executed.

## Accepted scope

- Live-service retesting is not required. Tests have established expected behavior
  when services are available. The mirror controls address availability changes,
  and another endpoint check would not establish permanent reliability.
- Other GPU/machine coverage and broader UX verdicts belong to beta release and
  user feedback. Release is a testing stage, not the end of development.
- Long-playback and maximum-capacity stress testing are not required. Typical-use
  benchmarks belong to Phase 6. Do not reopen settled performance experiments.
- Backwards compatibility with development-era projects is not required. No
  scientific analysis or visualization projects need that compatibility so far.
  Revisit the policy if needed after release.
- Rhys reports that practical interaction has checked out throughout development.
  Do not request a generic manual checklist. Identify a concrete unverified
  interaction before asking him to test it.
- Rhys supplied a fresh Virgo comparison with original `mbspect`. The
  [bounded comparison](VIRGO_COMPARISON.md) confirms very close spectra and small
  fitted-parameter differences. Known solver/covariance differences are plausible
  causes, but the agreement is less close than in the original accepted fixtures.
  Rhys subsequently accepted the scale of the differences. No new tolerance,
  fitting change or further investigation is required.
- Rhys confirms basic VR functionality and will investigate further headset/VR
  testing. This supersedes the earlier absence of any headset confirmation.

## Follow-up checks and axes confirmation

These originated in older test scripts but concern present behavior, rather than
loading old projects. Rhys authorized the three remaining checks. Their
[focused results](FINAL_CHECKS.md) now pass without application changes.
Rhys subsequently confirmed rendered axes behave exactly as expected, closing
that manual concern. The table retains the reasons for the follow-up coverage.

| Candidate | Concrete behavior and existing coverage |
| --- | --- |
| Single retained slice and activation rollback | Keep only one projection with one sampled plane. Verify 2D has one valid frame and the slice occupies its correct position. A deliberately injected failure at final activation should restore the preceding display, settings and resources. Current component/loading checks cover related rollback, but not this exact combined fixture. Source: `FRELLED 6/tools/check_advanced_edges.py`. |
| Rendered axes | View the XY, XZ and ZY faces from both directions. Verify numerical labels read upright and left to right, ticks/box edges remain visible, and labels face the selected view after redraw/stretch. Existing numerical coordinate/axis checks and figure renders cover related behavior. The older six-face pixel/orientation scenario is not in the maintained profile. Sources: `check_analysis_render.py`, `check_analysis_blender.py`, `check_axes_refinements.py` in `FRELLED 6/tools/`. |
| Automatic worker count | Verify the current rule, available logical CPUs minus two with a minimum of one, including CPU-count fallback. A real export should use that requested count and preserve correct pixels and cancellation cleanup. Current parallel-image tests establish related export/containment behavior, but the old automatic-count boundary test is excluded. Source: `FRELLED 6/tools/check_auto_workers.py`. |
| Blender exit during export | Quit a task-owned Blender while an export coordinator and workers are running. An independent observer must verify that all recorded processes exit and owned temporary work is cleaned without losing the preceding project assets. Current containment tests establish helper-owner death cleanup, but do not execute this exact Blender shutdown path. Source: `FRELLED 6/tools/check_blender_export_shutdown.py`. |

The three checks now use disposable fixtures, isolated preferences and current
storage/save contracts. No further manual action is required for these checks.
Rhys will perform cursory VR checks before final Phase 5 acceptance.

Survey-animation export and the implementation/release limitations in
[CURRENT.md](../../CURRENT.md) remain separately recorded. This clarification
does not assert that those paths have been tested or those limitations resolved.
