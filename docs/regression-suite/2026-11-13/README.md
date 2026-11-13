# Phase 5 regression repeat — 13 November 2026

The fresh complete maintained Windows profile passed **173 entries, with zero
failed or blocked**. The separate offline browser check passed **24 assertions**.
This is a full-profile pass after the [12 November fixes](../2026-11-12/FIXES.md),
not a reconciliation of focused follow-ups. No application or test code changed
during this repeat. Stage 31/Phase 5 remain open for final review and acceptance.

## Run and retained evidence

- Run: `1683c806a08f`, `--profile full`, Blender 5.2.1 LTS and its scientific Python.
- Revision: `8e016299e9bca84fe01ba231d141b4873f8780fe` on `phase3-project-assets`.
  The dirty-tree flag records Rhys's pre-existing `Roadmap.md` edit. Its contents
  were not changed by this task.
- Inventory audit: 451 current Python/PowerShell tools, 173 scheduled entries
  from 165 distinct scripts, with the 293-script Phase 2 baseline accounted for.
- Duration: approximately 34 minutes 37 seconds. This is not a benchmark.
- [Full aggregate](full-results.json) records all statuses, hashes, reports and logs.
- [Browser assertions](browser-checks.json) record conversions, CSV output,
  offline saved-page choices and absence of JavaScript errors in headless Edge.
- [Recovered-entry evidence](checks/) retains the assertion reports for every
  initially failing entry, plus the project-storage lifecycle check.

All logs, generated projects and the remaining assertion reports are retained in
`%TEMP%/FRELLED-regression-20261113/Runs/1683c806a08f/`. Outputs used the maintained
work-path helper, isolated image repository, management settings, temporary files
and Blender configurations. The full suite ran outside the sandbox to permit
native windows and Windows worker pipes. Its processes exited with code zero.

## Coverage of the corrected failures

All eleven originally failing entries passed in this single run:

| Area | Passing entries |
| --- | --- |
| Standalone snapshot converter | `particle_images` |
| SPH recovery and viewport depth | `stage21_sph`, `stage21_sph_viewport` |
| First-cube spectral stretch | `multivolume_refinements` |
| Quiet WCS diagnostics | `stage10b` |
| Asynchronous query history | `stage10c_history` |
| Region-figure fixtures and rendering | `stage13_region_figures` |
| Unattended preparation and shared PNG reuse | `particle_template`, `stage16_display_files`, `stage16_fits_template` |
| Copied/moved animation paths and cancellation | `stage16_cancellation` |

The associated base/extended animation, storage, numerical coordinate, component,
loading and viewport checks passed too. The extended animation report includes
the native/review assertions for unchanged shared PNG hashes, source-recipe
preservation, repeated Save Copy and destination-conflict protection.

Representative loading/recreation, HTML-table, SPH-depth and copied/moved animation
images were inspected. Retained examples are the [table display](table-display.png),
[flight display](flight-hud.png), [SPH foreground-depth case](sph-depth.png),
[copied frame](copied-frame.png) and [moved frame](moved-frame.png). The loading
capture has the encoding panel collapsed, so it does not establish the layout
of its expanded controls. The SPH image shows the green foreground particle
occluding the red halo, consistent with the numerical pixel assertions.

These checks cover the maintained deterministic profile on this machine. They
do not establish live provider availability, other-GPU behavior, headset support
or the deferred coverage listed in the [suite guide](../../REGRESSION_SUITE.md).
No settled benchmark or 8k image cube was run. Supplied inputs, normal preferences,
durable shared assets and user projects were outside the disposable run.

Rhys subsequently clarified [which testing exclusions matter for acceptance](ACCEPTANCE_SCOPE.md).
That decision supersedes treating the coverage limits above as a mandatory work list.
The [three additional focused checks](FINAL_CHECKS.md) subsequently passed without
application changes. They expand the maintained profile to 176 entries, which
has not been rerun as a single full selection. Rhys accepts the retained Virgo
differences and rendered axes. Next: his VR checks and final Phase 5 acceptance.
