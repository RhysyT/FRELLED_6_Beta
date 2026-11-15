# Phase 6, Stage 2 — isolated Windows extension prototype

Completed **15 November 2026**. This is a successful **dependency, worker and
extension-lifecycle experiment on Windows x64**, not an installable full FRELLED
release. No production viewer code, development blend or established Python
installation was changed.

## Result

A checksum-verified fresh Blender 5.2.1 installation built, validated and installed
a minimal extension containing **24 unmodified pinned wheels**. The extension
reuses stock NumPy and OpenImageIO. Blender imports the scientific libraries from
its isolated extension environment, and a separate instance of its bundled Python
can use those same libraries through a private child-process bootstrap.

The **PySide6 Essentials + shiboken 6.11.2** candidate works for the inspected
FRELLED spectrum window without installing the PySide6 metapackage or Addons.
The prototype ZIP is **157,540,519 bytes (150.24 MiB)**. Its size excludes Blender,
and it is not a prediction of the final FRELLED installer size.

The experiment also found a genuine **Windows MAX_PATH installation failure** in
the unmodified Qt wheel at this project depth. Using Windows extended-path
addressing for this profile's `BLENDER_USER_EXTENSIONS` resolved it without changing
the registry, normal preferences or upstream wheels. This requirement must inform
the Windows launcher, rather than being hidden by our test setup.

## Test location and preservation

Rhys requested the new folder **`../Beta Release Testing/`**, alongside
`FRELLED-dev`, the established `blender-5.2.1-windows-x64` and `User Stuff`.
All downloaded packages, extracted Blender, test installations, user resources and
working outputs for this stage live there. Its local README describes:

| Directory | Contents |
| --- | --- |
| `Blender/` | Fresh stock Blender 5.2.1 Windows x64 |
| `Downloads/` | Official archive/checksum and verified upstream wheels |
| `Profiles/main/` | Retained first normal-path attempt, which failed on MAX_PATH |
| `Profiles/extended/` | Successful isolated profile and installed dependency probe |
| `Prototype/` | Build sources and copied plotting fixture |
| `Packages/` | Validated prototype extension ZIP |
| `Work/` | Tiny image/I-O checks, plot screenshot/export and empty test blend |
| `Results/`, `Logs/` | Receipts, protected-file comparisons and execution logs |

No FITS inputs, durable image repositories or science projects were placed there.
The prototype is left installed in the successful profile after removal/reinstall
testing. A final process check found **zero processes executing from this test
installation**. The user can retain this folder for subsequent stages, then clean
it separately after closing any task-owned processes. It is outside Git. Retained
reports/evidence and prototype source survive its eventual removal.

Protected-file snapshots covered **293 files**: production runtime files, the
development blend, Rhys's main Roadmap, established installation distribution
metadata/records and normal Blender configuration files. Before/after hashes and
the enumerated file set were identical. This is a bounded file-preservation check,
not a snapshot of every Windows setting. Neither system Python nor the original
Blender's packages were installed into, removed or upgraded.

## Clean stock baseline

The official archive was downloaded from
[Blender's 5.2 release directory](https://download.blender.org/release/Blender5.2/)
and matched the published SHA-256:

`0e631dad7d0cad6d5d18abdd2e2550f6c0213215334eda00ddbd3d22b96ecb2c`

| Component | Fresh stock observation | Compared with development |
| --- | --- | --- |
| Blender | 5.2.1 LTS, `9e2066aef7ef` | Same baseline |
| Python | 3.13.13 | Same version |
| NumPy | 2.3.4 | Same version, reused directly |
| OpenImageIO | 3.1.13.1 | Same version, stock bindings available |

This resolves Stage 1's provenance uncertainty for these **Windows** stock
libraries. Linux/macOS stock versions and binding availability still need native
checks. The clean installation's standalone Python initially contained 22
distribution metadata entries, not the development environment's 61.

## Packaging and isolation mechanism

The [controller](../../../tools/stage2_packaging.py) builds a dependency probe from
[the prototype source](../../../tools/stage2_extension/__init__.py), using Blender's
own extension build, validate, install-file and remove commands. The local
repository module is `frelled_stage2`, and the installed module is
`bl_ext.frelled_stage2.frelled_stage2_probe`.

The 27-package conservative Stage 1 closure was reduced by:

- Reusing stock NumPy 2.3.4 instead of bundling another copy.
- Omitting the full PySide6 metapackage and its unused Addons requirement.
- Keeping Essentials and shiboken at the **same 6.11.2 versions**, along with all
  remaining pinned transitive requirements. No dependency was upgraded.

All 24 wheels were fetched from version-specific PyPI release metadata and checked
against the hashes retained in Stage 1. The wheel contents were not pruned,
vendor-rewritten or installed using pip. The test manifest uses a GPL-3.0-or-later
identifier for the experimental probe. The full application's release licence and
third-party notice review remain separate work.

Every Blender invocation receives explicit existing configuration, scripts,
datafiles and extension directories under the profile. Python user-site access and
bytecode writes are disabled. Matplotlib, temporary files and the final checks'
APPDATA/LOCALAPPDATA are redirected into that profile. The Qt probe scopes its
settings to a test identity and an INI location under its working output. Automatic
embedded scripts and network access are disabled for these Blender runs.

The child interpreter starts with **`-I -B`** and adds the explicit managed
extension dependency directory using `site.addsitedir()` **inside the private
child process only**. Blender's own `sys.path`/`sys.modules` are not altered by our
prototype. The private child exposes a copied `viewer` namespace solely to load
the authoritative, unchanged plotting fixture without executing the Blender-only
viewer initializer. This is a test fixture, not the production namespace design.

Worker outputs are routed through the existing `work_paths` helper with
`FRELLED_WORK_DIR` set beneath the beta test folder. The dependency directory
layout is the observed Blender 5.2.1 layout, not a promise of an API stable across
all future Blender versions.

## Checks and retained evidence

| Check | Actual result |
| --- | --- |
| Extension build and package validation | Passed with the clean Blender CLI |
| Installation through Blender's extension manager | Passed in the extended-path profile |
| First start and a separate restart | Registered panel/property and pinned imports present |
| External worker library discovery | Passed in isolated bundled Python, with recorded module origins |
| Small library/I-O checks | NumPy, in-memory FITS, HEALPix, SciPy filter, scikit-image contour, serial parmap, Pillow PNG and OpenImageIO EXR roundtrip passed |
| Disable/enable | Three cycles removed and restored the prototype's registration |
| Existing spectrum window | Opened with the native Windows Qt platform, rendered its Matplotlib canvas, toggled a control, exported PNG and closed |
| Qt file chooser | Non-native chooser shown and cancelled. The native Windows chooser was not automated. |
| Reduced Qt dependency set | Essentials/shiboken loaded, with PySide6/Addons distribution metadata absent |
| Extension removal | Package/registration absent on restart. Astropy, SciPy, Essentials and shiboken metadata no longer discoverable. |
| Reinstallation | Passed, followed by another worker/import check |
| Empty project save/reopen | New test blend retained a marker and installed registration with no embedded startup text |
| Preservation | 293 protected files unchanged. No test-installation processes left running at the check. |

The Qt window used the **unchanged FRELLED `SpectrumWindow` implementation** and
its real plotting/export helpers, with a small synthetic demonstration spectrum.
It was not a scientific extraction or parity test. The retained
[window screenshot](evidence/qt-spectrum-window.png) was visually inspected: the
curve, controls and annotations were visible without clipping. The screenshot
and [exported plot](evidence/qt-spectrum-export.png) do not establish all plotting
interactions or every Qt feature on other platforms.

See [summary.json](summary.json), [stock baseline](evidence/stock_baseline.json),
[wheel receipts](evidence/wheel_downloads.json), [manifest](evidence/blender_manifest.toml),
[Qt child result](evidence/qt-result.json), [lifecycle](evidence/lifecycle.json),
[removal](evidence/removed.json), [reopened project](evidence/project-reopen.json),
and [isolation receipt](evidence/isolation.json). Successful and failed logs are
retained under [evidence/logs](evidence/logs). Source/metadata fingerprints are in
the [protected-before](evidence/protected_before.json) and
[protected-after](evidence/protected_after.json) records.
Retained log copies strip trailing whitespace. Originals remain verbatim in the
external testing folder's `Logs/` directory.

## Windows long-path finding

The [first installation log](evidence/logs/install.log) records failure extracting
a deeply nested Qt QML object file beneath the normal-path profile's site-packages.
The ZIP itself was valid. This is an extraction/path problem, not a missing
scientific package or a reason to change its version.

The successful profile supplies a Windows namespace-prefixed extension root:

`BLENDER_USER_EXTENSIONS=\\?\C:\...\Beta Release Testing\Profiles\extended\resources\extensions`

Directory creation occurs before Blender starts. Ownership guards normalise
ordinary and extended Windows path spellings when checking containment. This
avoids changing Windows long-path registry settings or shortening paths through
drive mappings. Installation, lifecycle and removal were rechecked using this
setup. Stage 3's Windows launcher should carry this behaviour forward and explain
any remaining path constraints. Linux/macOS should use their normal path syntax.

## Full viewer startup and project reopening design

The experiment supports **an installed extension plus a dedicated isolated
launcher** as the initial route. A new application template is not necessary for
dependency installation or reopening registered data. It remains an optional way
to package startup UI defaults and native splash artwork later.

For full integration, keep installed code authoritative, register FRELLED before
opening its project, and initialise marked FRELLED scenes through the extension's
load lifecycle. New release projects should not need a developer-specific
`frelled_code_root`, neighbouring source checkout or embedded development startup
script. Existing source behaviour and scientific contracts must be preserved.
The empty-marker test establishes the Blender mechanism, **not successful migration
of the full viewer's handlers, panel filtering, saving or scientific scene state**.

## Next recommended bounded assignment

**Stage 3A: centralise runtime locations and worker bootstrap, retaining current
Windows behaviour.** Introduce one tested service for the running Blender's
bundled interpreter, installed resources and managed dependency path. Route the
existing scientific worker launch sites through it, using the child-only bootstrap
proved here. Preserve the existing Windows containment and cancellation contract.
Do not mix this first batch with scientific algorithms or broad UI changes.

Then assign separate batches for POSIX process lifecycle/multiprocessing and
animation ownership, followed by platform launchers, first-run working-folder
selection, saved-project launchers and the full installed-viewer wrapper. Native
Linux/Mac checks should follow those implementations. Keep the planned Mac target
conditional on confirming the tester has Apple Silicon.

No Linux/macOS run, full viewer installation, FITS cube loading, renderer, science
regression suite, live network survey or official moderation review was performed
in Stage 2. The prototype ZIP is kept locally for review, not published as a user
release.

## Reproduction

From `FRELLED-dev`, the controller phases are `fetch-blender`, `baseline`, `wheels`,
`build`, `exercise`, `project` and `archive`, in that order. It uses Python's
standard library, downloads only the specified versions, verifies hashes and
restricts mutable test products to `../Beta Release Testing`. `archive` copies
small evidence back into this report directory. It never deletes the test folder.
Existing logs receive numbered names rather than being overwritten.

The experimental sources and retained evidence are in Git. Blender distributions,
wheel files, installed dependencies, profiles, generated test blend and prototype
ZIP remain external. Read the controller and current report before resuming,
especially if the established or stock Blender version changes.
