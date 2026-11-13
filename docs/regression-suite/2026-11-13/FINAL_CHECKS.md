# Final three focused checks — 13 November 2026

Rhys authorized the remaining single-slice/activation, automatic-worker and
application-shutdown checks. **All three now pass**, without application changes.
The earlier [full 173-entry pass](README.md) remains valid for that selection.
The maintained profile now has **176 entries from 168 scripts**. The expanded
full profile was not rerun. These are three additional focused results.

| Check | Passing evidence |
| --- | --- |
| `advanced_edges` | [35 assertions](final-checks/advanced_edges.json) |
| `auto_workers` | [29 assertions](final-checks/auto_workers.json) |
| `blender_export_shutdown` | [5 assertions](final-checks/blender_export_shutdown.json) |

## What was established

**Single slices and activation:** A small 6 × 8 × 10 synthetic cube retains one
plane in each projection. XY, XZ and ZY independently pass one-frame Timeline,
both viewing directions and stretch 0, 1 and 2.5 checks at the original voxel
coordinate. The fixture uses current voxel coordinates, replacing the historical
centred 0.01-scale expectation.

Cached geometry is demonstrably staged before testing save behavior. The current
scripted save API correctly refuses active work. The registered native save-pre
handler is invoked explicitly, then the quiescent project is saved through
`viewer.saving.save_project`. Staging is removed and the previous dataset remains.
This does not claim a manual keyboard-save interaction was performed.

An injected exception occurs at final activation after the new metadata has been
installed. The check verifies restoration of dataset/volume metadata, appearance,
stretch, Timeline, resource counts, visibility and original PNG hashes. A subsequent
valid load recovers. An out-of-range index in an unpublished worker result is
rejected without replacing the display or changing its PNGs. Successful shared
assets are never corrupted or deleted as a test shortcut.

**Automatic workers:** CPU counts 1, 2, 3, 4, 8 and 12, fallback detection, invalid
requests and the explicit one-worker override pass. The real unpatched policy
selects **10 workers for 12 available logical CPUs**, confirmed by actual pool
PIDs. All **650 M33 PNG16 slices** agree with expected encoded and oriented pixel
arrays. Production cancellation leaves no owned processes or scalar scratch file
and preserves all completed project-image hashes. This is not a benchmark or a
maximum-capacity test. The old worker-cancellation coverage is retained here.

**Blender shutdown:** An independent ordinary-Python observer launches a background
Blender with isolated settings. It captures live handles for a real M33 export
coordinator and two workers before acknowledging the quit handshake. The child
rechecks that the processes and actual scalar scratch array exist immediately
before `bpy.ops.wm.quit_blender()`. Blender exits zero. The observer verifies all
three process handles are signaled and scalar scratch is removed **before the
observer exits or the outer runner performs cleanup**. The earlier saved blend
and project PNG hashes remain unchanged. Failure cleanup cannot establish a pass.
This tests actual application quit through Blender's operator, not a native
window-close click or forced crash.

## Runs, maintenance and scope

The initial focused run `0564b787c9c2` passed the first two entries. Its shutdown
child could not import `regression_paths`, so that entry failed fixture setup
before exercising shutdown. Adding the repository tools path to the child fixed
the harness. Fresh run `c418d3dfb137` passed the complete shutdown check.
[Initial aggregate](final-checks/initial-results.json),
[shutdown rerun](final-checks/shutdown-results.json), and
[three-entry reconciliation](final-checks/latest-results.json) preserve this distinction.
The original import-failure log and passing child log are retained too.

Disposable projects and complete logs remain under
`%TEMP%/FRELLED-final-checks-20261113/Runs/<run ID>/`. The maintained runner isolated
configurations, repositories, management settings and temporary files. Worker
tests ran outside the sandbox for Windows process/pipe access. Supplied M33 was
read-only. No preferences, durable user assets, legacy sources or viewer template
were changed. The inventory audit and scoped whitespace checks passed.

The three existing baseline scripts are now maintained manifest entries, replacing
their deferred inventory decisions. No new tool was introduced. The inventory
still accounts for 451 tools and all 293 baseline scripts.

Rhys confirms rendered axes and accepts the scale of the retained
[Virgo comparison differences](VIRGO_COMPARISON.md). No fitting change or new
tolerance is required. Next: Rhys's cursory VR checks and final Phase 5 acceptance.
