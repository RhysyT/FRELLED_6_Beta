# Stage 27 — Blender controls

Implemented, checked and accepted by Rhys on 6 November 2026. Stage 27 is complete.
The subsequent [native-console and startup fixes](CONSOLE_FIXES.md) resolve the
logging failures identified in Rhys's Another M33 test log.

## Interface and defaults

The new “Blender controls” panel follows “Safety limits” in “FITS Management”.
Its heading uses the existing question-mark help button. The help route opens
`FRELLED 6/docs/help/management-blender.md`, written by Rhys and reviewed.
The two update checkboxes share one row, with verbose mode and logging on the
next. “Standard Blender tools” uses a toggle button with a blue pressed state
in the current theme. Its operator still commits on release and defers region
changes, retaining the earlier crash workaround.

Checkbox states and the log-file path are saved in each viewer. Opening a viewer
restores its choices, including resuming logging when enabled. New viewers use
the following defaults. These are independent of saved Blender preferences:

- “Standard Blender tools” off. Enabling it restores the native viewport panels,
  toolbar, header and tool settings. Disabling it restores FRELLED's filtering.
- “Live display updates” and “View and projection updates” on. These separately
  control the two continuous sections of `runtime.tick()`. The former covers
  appearance, cursor tracking, regions, maps, particle updates and figure-preview
  synchronisation. The latter covers view-dependent axes and FITS projection
  selection. Job completion and pending display-mode construction keep polling,
  so switching off continuous display updates does not strand an existing job.
  Explicit button actions, animation handlers and drawing callbacks are separate.
- “Verbose mode” off. Newly generated routine FITS header warnings and Blender
  redraw-timing warnings are recorded quietly. Enabling verbose mode prints new
  occurrences. Previously suppressed messages are not replayed. Other warnings
  keep their existing filtering and console behaviour.
- “Save console log” off, with an empty file field showing “Specify log file
  location”. The normal Blender file-path widget provides its browser.
- An empty box labelled “Warning and error messages”. It shows the latest
  observed warning/error and wraps long messages inside the panel.

## Diagnostic capture

`blender_controls.py` owns the panel and live property proxies. Changes store a
snapshot in the viewer scenes' `frelled_blender_controls` custom property and
the save-pre handler captures the current state again. A load-post handler
restores the saved choices or the defaults for a new viewer. The warning box
itself remains specific to the current session. `diagnostics.py`
observes Python warnings and tees stdout/stderr through operating-system pipes.
Two reader threads forward output to the existing console and, when enabled, the
log. They do not call Blender APIs. A main-thread timer tails known worker logs
and requests panel redraws. Warning/error text is detected from warning callbacks,
worker warning records and console severity text, including traceback exceptions.

Logging appends to the chosen file. An empty path uses
`work_paths.directory('Jobs')/Logs/YYMMDD_HHMMSS_log.txt`, with the date and time
captured when the FRELLED diagnostics module first loads. The default directory
is created only when logging is enabled. Switching files or disabling logging
drains queued console output first. An invalid replacement path retains the
working file and restores its matching field. Opening/writing failures appear in
the warning box. No older console output is replayed into a newly enabled log.

`process_tree.py` registers the existing worker log with diagnostics and enables
structured routine-warning records in its child processes. `fits_warnings.py`
supports both package and standalone-worker imports. FITS job polling skips those
structured records because diagnostics handles their quiet/verbose behaviour.
Worker logs are included as well as relayed console text, so some worker messages
can appear twice in the diagnostic file. No scientific data or image-storage
policy was changed.

Unregistering restores console descriptors/Win32 handles and the previous warning
hook/filter list. Normal process shutdown also drains capture through an exit
hook. Capture starts during viewer registration. Messages before registration,
and output produced after diagnostic shutdown, are outside that capture period.

## Validation

### Compact layout refinement

The final GUI-only refinement was inspected in native Blender 5.2.1 using an
isolated configuration with preference autosaving disabled. A disposable copy
of `tools/review_stage27_tools_toggle.py` adjusted the click position for the
shorter panel and omitted the unchanged save/reopen scenario. Three programmatic
on/off cycles and six simulated held clicks with small pointer movements passed,
including the native header state after each release. The process exited normally.
See [check summary](BLENDER_CONTROLS_COMPACT_CHECKS.json) and inspected screenshots
with tools [off](blender-controls-compact-off.png) and
[on](blender-controls-compact-on.png). Both checkbox pairs fit without clipped
labels at the maintained sidebar width. No runtime, property, persistence or
diagnostic behaviour changed, and the broader integration suite was not rerun.
Rhys subsequently drafted the help entry. Review against the implementation
identified that logging captures all console output and uses the default filename
`YYMMDD_HHMMSS_log.txt`, rather than the draft's `YYYYMMDD_HHMMSS.txt`.
The introduction also needed “the ‘View and projection updates’ option”, and the
first bullet had a double space. These review corrections are now applied,
including the two-digit year in the default filename. Rhys marked Stage 27
complete on 6 November 2026.
Safety limits help was renamed byte-for-byte to `management-safety-limits.md`
and its `panel_help.PAGES` route updated. The panel still supplies the
`safety_limits` help key. Static route and help-parser checks passed for both
pages. No new native-window check was run for this filename-only change.

### Save persistence and tool-toggle refinement

Rhys accepted the display switches and warning box, then requested saved states
and reported a crash when standard tools were switched off. The retained
[crash excerpt](BLENDER_TOOLS_CRASH_EXCERPT.txt) identifies Blender's
`do_but_ANY_drag_toggle` / `button_activate_state` event handling. Programmatic
on/off cycles alone did not reproduce it. The original checkbox callback changed
visible regions while Blender was still handling its button, matching a button
lifetime problem. The control now uses a checkbox-style operator that commits
on mouse release and defers region changes to a timer. Panel filtering uses the
applied state, so it changes with the deferred region update.

The refined check passed [36 background assertions](BLENDER_CONTROLS_SAVED_CHECKS.json),
including all saved flags/path, reopening, new-file defaults and resumed logging.
A [fresh-process check](BLENDER_CONTROLS_RESTART_CHECKS.json) independently loaded
that saved viewer and verified its flags, path and new log output. The
[native toggle review](BLENDER_TOOLS_TOGGLE_CHECKS.json) exercised three drawn
programmatic on/off cycles and six real mouse clicks, including held clicks and
small mouse movements before release. It also checked interactive save/reopen
and disabling restored tools. The resulting
[disabled-tools screenshot](blender-tools-clicks-disabled.png) was inspected.
The original 106-assertion storage regression below was not rerun for this
save/toggle refinement.

### Initial implementation checks

`tools/check_stage27_blender_controls.py` ran in Blender 5.2.1 with isolated
configuration, temporary job/repository/settings directories and preference
autosaving disabled:

- [33 background assertions](BLENDER_CONTROLS_CHECKS.json): exact control defaults,
  native panel/header restoration, independent polling controls and projection
  switching, retained job polling, quiet/verbose Python and real contained-worker
  warnings, native Blender operator warnings, Python stdout/stderr, C stdio,
  descriptor and Win32 output capture, dated/custom paths, invalid-path recovery,
  logging boundaries, the initial session behaviour and unregister/register cleanup.
- [33 native GUI assertions](BLENDER_CONTROLS_GUI_CHECKS.json), overlapping the
  functional checks, plus actual panel drawing, placeholder help opening and a
  usable restored Win32 stdout handle. Screenshots were inspected for
  [defaults](blender-controls-defaults.png),
  [enabled controls and wrapped warning](blender-controls-enabled.png), and
  [placeholder help](blender-controls-help.png).
- The existing management integration check passed all
  [106 assertions](BLENDER_CONTROLS_STORAGE_REGRESSION.json), covering real FITS
  workers, storage, packing, saves/reopening, failure retention and recovery.
  Its first sandboxed attempt was blocked by Windows multiprocessing-pipe access.
  The successful rerun used the same isolated setup outside the sandbox.

Early checks caught a property-setter return-value error, native startup-test
timing, and a warning-filter experiment that exposed normally hidden deprecations.
These were corrected before the retained successful checks. Native screenshots
also led to a larger inset for warning text and waiting for updated panel bounds
before scrolling the test viewport. Earlier transient logs remain in the named
temporary check folders. No test saved the development blend or normal user
preferences. Large-console throughput, forced process termination and disk-full
recovery were not stress-tested. Cross-platform native capture was not validated.
