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

Rhys subsequently confirmed that Explorer was responsible for the lock.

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

Nothing was deleted during this review.

## Remaining folders outside B4, Blender and Downloads

Rhys requested this wider review after the initial list. A complete extended-path
inventory, with zero traversal errors, identifies **11.97 GB** of additional
disposable files at inspection time. Some earlier extraction copies had already
disappeared before this inventory. No deletion was performed by the assistant.
[Exact folder names, package filenames and sizes](evidence/remaining-cleanup-inventory-2026-11-24.json).

| Removable folders/files | GB | Purpose |
| --- | ---: | --- |
| `Stage3C` through `Stage3M` | 5.95 | Superseded installation/lifecycle harnesses, private libraries and generated test projects |
| Six `m-*` folders and `ms-htywzr1n` | 2.87 | Isolated Stage 3M science/animation test runs |
| `Profiles` | 0.98 | Stage 2 isolated test profiles, separate from normal preferences and the installed release profile |
| Old Stage 2/3/4 handoff ZIPs inside `Packages` | 1.13 | Superseded Windows/Linux installation test deliveries |
| `R1`, `R2`, `R3` | 0.49 | Generated regression fixtures and runtime outputs. Selected reports, failures and crash traces are retained in Git |
| `B5`, `B6`, `LF1`, `LI1`, `LR1`, `Work`, remaining `P3` and `P4` | 0.40 | Refinement checks, old HTML previews and small verification remnants |
| `Prototype` | 0.16 | Stage 2 dependency-probe staging, including copied wheels |

The Stage 3 Blender files are copied empty layouts and synthetic installation,
save/reopen and animation fixtures. They are distinct from the rendering
prototype/benchmark builds retained below. Removing these historical harnesses
means their fixture/dependency chains must be regenerated before rerunning them.
Neither current source startup nor installed beta.4 uses these test directories.

Keep **`ML1`, `MS1`, `MT1`, `RP1` and `TP1`**, which contain the earlier rendering
prototype blends and benchmark evidence. Also keep these five files in `Packages`:

- `FRELLED_M33_Lookup_r1.zip`
- `FRELLED_M33_Shader_r1.zip`
- `FRELLED_M33_Texture_r1.zip`
- `FRELLED_Minimal_Transparency_r1.zip`
- `FRELLED_Transparency_Path_r1.zip`

Together these probe folders/ZIPs occupy **0.714 GB**. Do not delete `Packages`
wholesale under this recommendation. Its other files are the superseded Stage
handoffs enumerated in the inventory.

Keep the tiny `Logs` and `Results` folders and the top-level returned reports,
result ZIPs and screenshots as original evidence. The top-level files total
about **11 MB**, so removing them offers little space benefit. `B4`, `Blender`
and `Downloads` remain outside this wider review.
