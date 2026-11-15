# Stage 1 — portability and installation constraints

Source audit at `2e130a6`. No runtime changes made. Paths below are relative to
the repository. The [machine-readable source audit](source_audit.json) retains
line locations, excerpts and source fingerprints. Search candidates were reviewed
as described below, not treated automatically as bugs.

## Blocking Linux/Mac execution

| Area | Source evidence | Required work |
| --- | --- | --- |
| Worker interpreter discovery | `viewer/jobs.py:53`, `image_recovery.py:47`, `navigation.py:375`, `particle_jobs.py:69`, `catalogue_queries.py:343,366`, `query_import.py:32,100`, `spectrum_ui.py:263`, `surveys.py:252` | Ten constructions across eight viewer files assume the Windows Blender directory layout and `python.exe`. Spectrum code also fixes `5.2`. Use a shared resolver for the exact running Blender, including macOS app-bundle paths. |
| Worker containment | `viewer/process_tree.py:34–38,84–87` | Explicit non-Windows rejection and Windows Job Objects. Preserve process limits, cancellation, parent-death cleanup and owned-child shutdown in platform implementations. Do not replace this with an unbounded detached subprocess. |
| Multiprocessing export | `viewer/External_RenderImages.py:105–110` | For more than one worker, imports `multiprocessing.popen_spawn_win32` unconditionally and changes its `_winapi`. Restrict the Windows console workaround to Windows and retain guarded spawn behaviour elsewhere. Fixing `ProcessTree` alone is insufficient. |
| Standalone animation lifecycle | `frelled_animation/client.py:17–29,42–49,85–128` | PID creation tokens call `WinDLL` unconditionally. Default Blender discovery searches Windows development folders. Cancellation/abandoned-job recovery needs portable process identity and ownership handling, not just renamed executable paths. |

The standalone animation API also loads helper files from a sibling `viewer/`
directory, and background Blender animation code imports top-level `viewer` and
`frelled_animation`. Keep both API and background execution routes in the design.

## Packaging and startup

- `viewer/startup.py:7–23` finds a neighbouring source directory, falls back to
  scene `frelled_code_root`, modifies `sys.path` and replaces top-level `viewer`
  modules when switching installations. Installed extensions need their registered
  package identity and explicit resource lookup. Reopened projects must not depend
  on a developer checkout or blindly execute an old path.
- The master blend's embedded `FRELLED_startup.py` matches the source, but its
  scene currently stores `C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6` as
  `frelled_code_root`. This is a release-template sanitisation item. The present
  neighbouring-directory route explains why it works in development. Build a new
  release copy later, preserving this retained development template and evidence.
- Standalone catalogue, query, particle and spectrum workers construct local
  `viewer` namespaces to avoid importing the Blender-dependent package initializer.
  This separation is useful, but the eventual extension/bootstrap must preserve it
  under installed paths. Do not make a worker import Blender's `bpy` accidentally.
- `viewer/display_animation_worker.py:12` modifies the background process search
  path. `animation_setup.py` and `animation_frames.py` also expect the animation
  package at the installation root. Audit these together with the public animation
  examples, not solely the main viewer initializer.
- `viewer/__init__.py` already has registration and cleanup, but it also installs
  handlers, keymaps, timers and panel filtering. `filter_panels()` unregisters /
  re-registers other panel classes with scoped poll callbacks. Check isolation,
  idempotence and restoration before claiming compatibility with other extensions
  or official listing. No failure was reproduced in this inventory.

## Launchers and filesystem ownership

- Root `Open_FRELLED.cmd` delegates to the maintained `.cmd` launcher. That launcher
  supports `FRELLED_BLENDER`, then searches development paths and PATH. It does
  not select separate configuration/extensions resources. Preserve session keymap
  behaviour, but provide platform launchers and explicit isolated user resources.
- `viewer/saving.py:15–39` writes `.cmd` reopen launchers for saved projects, with
  relative/absolute installation paths. This must use the release launch contract
  on each platform and survive installation moves/update handling as designed.
- `viewer/work_paths.py:6–24` defaults to `User Stuff/Testing` and creates
  `Jobs/<kind>/<UUID>`. `image_repository.py:12–17` defaults to
  `User Stuff/Image Repository`. Replace depth-dependent defaults with the agreed
  first-run working root and keep durable images apart from disposable jobs.
- `image_repository.py:290–294` stores settings under `LOCALAPPDATA/FRELLED` or
  directly under the home directory when `LOCALAPPDATA` is absent. Select explicit
  platform configuration locations. Settings should remain discoverable when the
  central repository changes and be inherited intentionally by workers.
- `project_folder.py:137`, `project_assets.py:210` and image/work-root guards use
  fixed parent depths to identify the installation. Extension nesting changes that
  meaning. Centralise the installation/resource boundary before adapting these
  safeguards. Preserve the accepted shared-image/project ownership contract.
- `spectrum_worker.py:26,96,155` uses the installation root as the default standalone
  plot directory. The Blender job wrapper supplies explicit staging/output paths,
  so this is a public CLI-default issue rather than proof of a normal viewer write
  into the installation. Give standalone use a writable destination contract too.
- Animation and encoding subprocess environments set `TEMP`/`TMP`; check Linux/Mac
  `TMPDIR` and subprocess cache/config inheritance as part of isolation.

No user-specific absolute path was found in the scanned runtime Python/JS/HTML
source. The saved scene path above demonstrates why source search alone is not
enough. Saved user project paths are a different ownership category and should
not be erased as blanket release cleanup.

## Guarded enhancements and external facilities

- `image_repository.process_alive()` has a POSIX `os.kill(pid, 0)` route already.
  `spectrum_outputs.hide()` confines Windows file attributes to Windows. These
  are not the unconditional worker blockers above.
- Diagnostics and native help-window sizing contain Windows APIs with guards.
  Retain their fallback behaviour, then inspect actual Linux/Mac console output
  and help-window layout. Pixel-identical native-window placement is not implied.
- Browser links use Python's `webbrowser`. Catalogue/survey transports use
  standard-library HTTP/SSL. Test target certificate and browser behaviour later,
  without inventing new third-party runtime requirements from installed packages.
- Movie encoding launches the same Blender in background mode and uses its FFmpeg
  support. It does not currently require a separate system `ffmpeg` executable.
- The VR panel uses Blender's `viewport_vr_preview` and build-time OpenXR support.
  Dependency availability on Windows is not a claim of working VR on macOS/Linux.
  Further VR development remains deferred under the accepted project scope.

## Official extension constraints to address later

There is no `blender_manifest.toml` in the current maintained application, and no
release licence has been applied. The runtime scan found **no `online_access`
checks** despite catalogue, name-resolution and survey networking. File/network
permissions and Blender's online setting must be integrated, including worker
requests, to follow the
[official guidelines](https://developer.blender.org/docs/handbook/extensions/addon_guidelines/).

Moving from trusted development startup to an installed extension should preserve
ordinary scientific functionality. Respecting an explicit offline setting adds
an unavoidable environment-dependent refusal path, which should be explained and
agreed as part of implementation rather than mistaken for a survey failure.

The guidelines also restrict global import manipulation and interference with
other add-ons. Review the startup and panel-filtering mechanisms above against
those rules before submission. Bundled wheel/library and artwork licences require
their own check. This audit establishes work items, not moderation acceptance.
