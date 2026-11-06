# Native-console logging and startup isolation — 6 November 2026

Rhys authorised both fixes identified in the
[Another M33 log assessment](LOG_REVIEW.md). Implemented and checked, ready for
review in a fresh Blender process. The user's log, M33 viewer and preferences
were not modified.

## Native console capture

Windows console launches create Python `_WindowsConsoleIO` streams. Redirecting
their descriptors to pipes left those streams using console-only operations.
That caused the exact `OSError: Incorrect function` and `lost sys.stderr`
messages observed by Rhys. Redirected test launches used ordinary file streams
and had not exposed this difference.

`diagnostics.py` now temporarily replaces native-console Python streams with
UTF-8 `FileIO` text wrappers that work with the capture pipes. Matching
`sys.__stdout__` / `sys.__stderr__` aliases and existing logging handlers that
retained those streams are replaced too. File/pipe streams in redirected
launches are left as they are. The original streams and logger destinations
are restored when capture stops. Wrappers do not own Blender's descriptors.

Capture threads forward native-console output with `WriteConsoleW`, preserving
Unicode without changing the console code page. Redirected destinations retain
byte forwarding. Log files remain UTF-8. No Blender APIs run in the reader
threads. Private drain markers still keep file changes and logging on/off at
the correct output boundary.

Partial capture installation now rolls back descriptors, streams and warning
hooks. File open/write/close failures and diagnostic announcements are contained
and recorded in the warning box. Reader/drain failures produce an explicit
error instead of silently assuming queued output was written. A failed path
replacement continues to preserve a working log.

## Essential startup before optional resources

`blender_controls.register()` now installs properties and handlers only.
`viewer.register()` completes the essential registrations, including project
settings, and sets `_registered` before calling `blender_controls.activate()`.
Capture activation and saved logging restoration can therefore no longer
prevent those essential properties from being registered.

Saved logging changes use a separate guarded boundary. An unexpected activation
exception closes the optional file and records the reason while the remaining
viewer settings are restored. Capture-start and optional-cleanup exceptions
are also contained. The load-post restoration path uses the same guard. Users
can retry enabling logging after the underlying problem is resolved.

This does not broadly suppress unrelated viewer-registration failures. It
contains failures in the optional diagnostic operations involved in this bug.

## Validation

All checks used Blender 5.2.1, isolated existing configuration directories,
disabled preference autosaving and temporary working/repository/settings paths.

- The [exact earlier reproduction](BLENDER_CONSOLE_FIXED_PROBE.json) now reports
  working Python stdout/stderr, complete registration, available project settings
  and an open log. Both original streams were genuine `_WindowsConsoleIO`.
- [30 native-console assertions](BLENDER_CONSOLE_FIX_CHECKS.json) passed using
  `tools/check_stage27_console_startup.py`, launched with `--start-console` and
  no stdout/stderr redirection. They cover saved logging-enabled startup,
  cached logger streams, Python/descriptor/Win32/C output, quiet/verbose warnings,
  UTF-8 files and actual console-buffer Unicode (including a non-BMP character),
  logging on/off, and restoration of original streams/handlers. Deliberately
  injected announcement, capture-start, cleanup, log-activation and second-pipe
  installation failures leave essential registration usable and report errors.
  Load-post failure containment, rollback and recovery/re-enabling also passed.
- The existing [36 focused redirected assertions](BLENDER_CONSOLE_REDIRECTED_CHECKS.json)
  passed, covering defaults, background controls, real worker warnings,
  descriptor/Win32/C capture, file switching, invalid paths, save/reopen and
  unregister/register. These ran after the main implementation. The subsequent
  cleanup-exception guard was additionally exercised by the native suite.
- The [106-assertion management integration](BLENDER_CONSOLE_STORAGE_REGRESSION.json)
  passed after the startup-order change, including real FITS workers, storage,
  packing, saves/reopening, failures and recovery. It ran outside the sandbox
  because Windows multiprocessing pipes require that in this environment.

The first new native test needed its stream-inspection assertion adjusted:
the replacement's `.buffer` is directly a `FileIO`, rather than a buffered
object with `.raw`. That was a test correction. Successful evidence is retained
above. The temporary native logs intentionally contain injected diagnostic
failures during the failure-handling checks.

No visual panel layout changed. The Unicode check reads the actual console
buffer with its window hidden. Large-output throughput, physical disk-full
conditions, forced termination and cross-platform native capture were not
stress-tested. Explicit console visibility toggling was not exercised. The
earlier checkbox and help-window visual evidence remains in
[Blender controls](BLENDER_CONTROLS.md).
