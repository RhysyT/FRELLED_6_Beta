# Blender execution and bounded migration

Read for implementation/execution tasks. Commands are recipes, not instructions to run tests on every conversation start. Paths are relative to the project root.

## Environment and execution

Development now uses the `FRELLED-dev/` Git checkout. Blender is external to it:
`../blender-5.2.1-windows-x64/blender.exe`, observed 5.2.1 LTS, build
`9e2066aef7ef`, Python 3.13.13. Bundled interpreter:
`../blender-5.2.1-windows-x64/5.2/python/bin/python.exe`. NumPy 2.3.4 and scientific
dependencies are installed. Consult environment evidence only for dependency
work. Runtime launchers also accept the full executable path in
`FRELLED_BLENDER`. Historical tool recipes may assume Blender/FITS are directly
under the workspace root. Supply external paths and inspect output destinations
before reusing them. Do not copy Blender or FITS into Git to satisfy an old recipe.

The recorded Mint executable is `/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
Linux README commands should include this full path for copying and pasting,
unless newer evidence establishes a different location.

Phase 6 packaging experiments use the separate `../Beta Release Testing/`
installation and profiles. [Stage 2](phase6-installation/stage2/README.md) records
the proven Windows setup and controller. Explicitly create/select all user-resource
directories, not just a different executable. Its successful extension root uses
Windows extended-path addressing to extract unmodified Qt wheels at this path
depth. Keep the established installation above intact. Direct disposable work
through `work_paths` with `FRELLED_WORK_DIR` under the beta testing folder.
Before a Windows run, allow for the complete generated product paths, including
hashes and run IDs. A short job root beneath the authorised testing folder should
keep ordinary paths below 240 characters where practical. Extended-path wheel
extraction does not also solve long scientific-output paths. The Stage 3E harness
uses the shorter `Stage3E/Jobs/e-*` location. No registry change or drive mapping
is needed for that arrangement.

Edit external Python normally. Blender executes it using `--python`; scripts use `bpy`/BMesh to create meshes, nodes, collections, embedded Text blocks and saved `.blend` files. The standalone interpreter supports scientific/image processing but does not supply Blender's normal `bpy` context. Run Blender-dependent scripts inside Blender.

Existing lightweight environment check, only when relevant:

```powershell
& '../blender-5.2.1-windows-x64/blender.exe' --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/check_science_environment.py
```

For a task script, replace the final path; use `--` before script arguments. For a blend inspection, place its quoted path before `--python`. Argument order matters. `--disable-autoexec` prevents embedded startup but does not stop an explicitly requested `--python` script from executing/writing files. Inspect output paths before running scripts; benchmark builders overwrite their own artifacts.

User-facing viewers use the `Open_*.cmd` pattern: local Blender, `--enable-autoexec`, quoted blend path, no `--factory-startup`. This enables trusted project scripts without changing global preferences; do not apply it to unknown files. For automated GUI checks, **create the isolated config directory first**, set `BLENDER_USER_CONFIG` explicitly, assert `bpy.utils.user_resource('CONFIG')` resolves there, and set `bpy.context.preferences.use_preferences_save = False` before importing the viewer. `BLENDER_USER_RESOURCES` alone with a nonexistent directory fell back to the normal preferences path in the Stage 5 test. To suppress first-run/splash UI, create preferences only in the asserted isolated config using a background setup; do not save normal user preferences. Keep these environment settings out of user launchers. [Incident and final checked workflow](../FRELLED%206/docs/ANALYSIS_AXES.md#corrections-and-test-incidents).

The same trusted-startup rule applies to GUI tests of our copied templates.
`--enable-autoexec` must precede the blend path. Dependency/preference preparation
can run through an earlier `--python` argument, before Blender opens the template.
Loading with `--disable-autoexec` and later executing its startup text explicitly
can leave Blender's blocking popup visible. That workaround should not be used
for full-viewer GUI checks. Unknown files and deliberate startup-suppression
inspections retain `--disable-autoexec`. Global trust preferences stay untouched.

Keep new outputs in a named workspace folder; use copies for tests that may save. Launch only needed windows, obey tool/sandbox approvals, and close only task-owned processes. The external old Blender installation remains untouched.

The opt-in `Start_FRELLED.cmd` / `Start_FRELLED.sh` source route now prepares a
separate launch profile and first-run working folder. `Open_FRELLED` retains its
ordinary source route. Saved projects from an isolated session remember that
profile. See [Stage 3G](phase6-installation/stage3g/README.md) for its tested
Windows API scope and passing native Mint confirmation. Dependencies must already
be available for ordinary source use. This is not the installed extension.

Generated Windows reopen files require CRLF. Stage 3G reproduced a real CMD
failure for the prior LF files with punctuation/Unicode names. Existing owned
launchers are corrected when resaved, while custom files remain protected.

The [Stage 3H extension prototype](phase6-installation/stage3h/README.md) defers
viewer activation until Blender leaves its restricted extension-registration
context, or until the pre-load handler can register saved properties. Its
script-free empty layout and private dependency injection are test fixtures.
It does not replace the established source launchers or provide release startup.

[Stage 3I](phase6-installation/stage3i/README.md) adds explicit installed-module
startup through the isolated profile launcher and generated project reopen files.
The test-owned dependency preparation remains separate from production startup.
Native Mint Stages 3H and 3I passed.

For future test ZIPs, use a top-level folder named for the stage/package and
verify that root explicitly. A Stage 3H/3I builder variable collision produced a
README-named extraction folder despite passing member hashes. The corrected
builders use separate variables. Stage 3I r3 also passed an actual extraction check.

[Stage 3I's native result](phase6-installation/stage3i/NATIVE_RESULT_2026-11-18.md)
passes startup/save/reopen after the observer readiness correction.
[Stage 3J](phase6-installation/stage3j/README.md) tests the installed viewer with
22 non-Qt wheels managed by Blender. Its observer supplies no scientific path.
Windows removal of loaded native modules can defer cleanup until the next fresh
process. The Stage 3J Windows check verifies that cleanup before claiming removal.

[Stage 3K](phase6-installation/stage3k/README.md) checks two marked installed
versions and removal/reinstall while hashing the saved project, original launcher,
workspace setting and retained work. It leaves its final prototype installed only
in the new disposable profile. Native Stages 3J and 3K passed.

Update: native Stage 3K passed. [Stage 3L](phase6-installation/stage3l/README.md)
checks dependencies in a child before starting the installed GUI. Current installed
builds must ship `installed_dependencies.py` and the platform's generated
`dependency_pins.json` beside `launch_profile.py`. Ordinary source startup skips
this probe. [Native Stage 3L](phase6-installation/stage3l/NATIVE_RESULT_2026-11-18.md)
passed all 143 checks. [Stage 3M](phase6-installation/stage3m/README.md) passes
131 Windows installed science/animation and partial-registration recovery checks,
plus 11 source-animation compatibility assertions. The matching native Mint
closeout also passes all 131 assertions. Stage 3 is accepted for its agreed
Windows/Mint scope. See the [native assessment](phase6-installation/stage3m/NATIVE_RESULT_2026-11-18.md). Installed animation workers now require the repository-aware
preferences prepared by the client, and retain the installed module namespace.
Factory startup remains on the source worker route. An activation cleanup error
requires a Blender restart before another registration attempt.

## Testing without Computer Use

- Background Blender handles API checks, construction, save/reopen audits and offline Eevee renders; JSON records results.
- Visible Blender launched with `--python` can use timers, viewport context overrides and redraw calls to exercise startup/viewport behaviour. `tools/check_cube_master_viewport.py` demonstrates the mechanism but is fixture-specific, not a generic viewer test.
- Computer Use is optional for actual menu/input interaction. Tool availability may differ by session/model; the core execution path does not require model-specific UI control.
- Rendered-image inspection and Rhys's visual checks remain important. Background renders do not establish interactive responsiveness; scientific correctness needs numerical tests independently of screenshots.

Sol can use the same command/API workflow when its session has shell/filesystem tools and the project access. It need not drive Blender by mouse. The Astra/Sol split is a project preference, not a guarantee that every port is trivial or correct.

## Routine migration

1. Start with one named behaviour/script and agreed interface. Find its entry in `inventory/FEATURES.md` or search `inventory/SCRIPT_INDEX.md`; read only relevant source/dependencies.
2. Write new implementation outside protected exports. Check globals, `bpy.context`, operators, properties, Python/library differences and scientific units/coordinates. Preserve behaviour rather than every workaround.
3. Test the changed behaviour with a meaningful small fixture; use Blender for API/context checks. Numerical operations need expected arrays/units. Check registration/unregistration and resource cleanup when changed. Do not run the full performance suite for routine ports.
4. Report changed files, checks/outcomes, limitations and any concrete visual checkpoint. Update handoff/parity status only for behaviour actually implemented/verified.

## Across conversations

Use the same saved project directory in a new conversation. Do not depend on access to old messages, process IDs, Python sessions or hidden state. Fresh conversations reduce inherited history, but cannot guarantee compaction will never be needed. Files are the durable handoff.

Phase 2 is accepted and the maintained source is now in this Git checkout.
Await Rhys's next bounded scope. Do not restart the completed basic-viewer design.
For later implementation assignments (fill in after an agreed design):

> Read AGENTS.md and docs/CURRENT.md. Implement [one feature] to the contract in [design path/section]. Relevant legacy entry point: [script]. Acceptance checks: [specific behaviour]. Preserve the rendering architecture; use Blender CLI/Python for checks. Update the handoff with results and remaining issues.

At completion, replace stale status in CURRENT rather than appending all activity. Add durable evidence/design links to the index. Preserve failures, pending choices and next action. Avoid overlapping edits across simultaneous conversations unless coordination is explicitly arranged.
