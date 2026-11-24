# Installation support and cleanup review — 24 November 2026

Rhys reports that both beta.4 installers work, including his local fresh Windows
installation. No source or launcher behaviour was changed for this review.

## Baseline refusal

`tools/release/bootstrap.py:validate_blender` deliberately requires Blender
5.2.1, Python 3.13.13, NumPy 2.3.4 and OpenImageIO 3.1.13.1. It runs before
extension repository preparation/installation. A different Blender version is
expected to fail this check. The generic console message is `baseline failed`,
with a path to the detailed setup log. Without the tester's exact log, the
particular failed assertion is unknown, but the reported wrong Blender version
is consistent with this deliberate refusal.

## Disposable fresh-install folder

Windows Explorer, `explorer.exe`, PID **13920**, held four directory handles
under `C:\Users\rhysy\Documents\Codex\FRELLED 6\DISPOSABLE FRESH INSTALL TEST`,
covering that directory and its `FRELLED-6.0.0-beta.4-windows-x64-setup`
subdirectory. Explorer also had a window open at the test root. No Blender or
Python process was running at inspection time.

Closing that Explorer window or navigating it elsewhere should release those
handles. Explorer was not stopped and the folder was not deleted. A broad
handle diagnostic stalled and only that task-owned diagnostic was stopped.
The successful bounded Explorer scan examined 294 disk handles with zero
timeouts. Process IDs describe this inspection and may change later.

## Cleanup candidates

The directory inspected was `../Beta Release Testing/`. The following old
release builds, installation checks and extracted verification copies are
disposable. Their source/checkers and retained results remain in Git. Sizes
use decimal GB. These specific paths were measured with extended-path APIs,
without traversal errors or following junctions.

| Path under Beta Release Testing | GB |
| --- | ---: |
| `B4/n22` | 4.349 |
| `B4/b10` | 4.296 |
| `B4/lk1` | 1.530 |
| Existing `B4/t-*` directories | 7.889 |
| `B4/retry-ugot18n1` | 0.612 |
| `P3/d` | 0.350 |
| `P4/delivery/l` | 0.248 |
| `P4/delivery/w` | 0.217 |
| **Total** | **19.490** |

Keep **all of `B4/n23`**, the current release build. Its originally recorded
Linux setup ZIP was not visible to either ordinary or unsandboxed filesystem
checks, while Rhys reports the original chat link still works. This discrepancy
is unresolved. No file was moved, deleted or regenerated during this review.
The staged Linux setup folder and its extension are present.

Keep `Downloads/` and `Blender/` for convenient future builds/checks. They are
reproducible caches/infrastructure rather than user data, but deleting them would
require preparing them again. Earlier `Stage3*`, `Profiles/`, prototype and
benchmark folders were not included in this bounded removal list. Source,
retained evidence, the established Blender installation and `User Stuff/` are
outside the proposed cleanup.

No deletion is authorised by this review alone, and nothing was deleted.
