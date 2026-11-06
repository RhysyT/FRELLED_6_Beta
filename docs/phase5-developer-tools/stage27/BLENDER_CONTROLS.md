# Stage 27 — Blender controls

Implemented and checked on 6 November 2026. Ready for Rhys's review.

## Interface and defaults

The new “Blender controls” panel follows “Safety limits” in “FITS Management”.
Its heading uses the existing question-mark help button. The help route opens
`FRELLED 6/docs/help/management-blender.md`, containing only `PLACEHOLDER`.

All controls are session-only, shared across viewer windows and retained when
opening another viewer in the same Blender process. They are not project settings
or saved Blender preferences. A new process starts with:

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

`blender_controls.py` owns the panel and session properties. `diagnostics.py`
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

`tools/check_stage27_blender_controls.py` ran in Blender 5.2.1 with isolated
configuration, temporary job/repository/settings directories and preference
autosaving disabled:

- [33 background assertions](BLENDER_CONTROLS_CHECKS.json): exact control defaults,
  native panel/header restoration, independent polling controls and projection
  switching, retained job polling, quiet/verbose Python and real contained-worker
  warnings, native Blender operator warnings, Python stdout/stderr, C stdio,
  descriptor and Win32 output capture, dated/custom paths, invalid-path recovery,
  logging boundaries, opening another viewer and unregister/register cleanup.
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
