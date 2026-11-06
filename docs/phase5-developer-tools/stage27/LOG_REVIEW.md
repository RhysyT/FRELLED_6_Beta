# Native-console log assessment — 6 November 2026

The following is the original assessment. Rhys subsequently authorised both
fixes. See [implementation and validation](CONSOLE_FIXES.md).

Rhys requested assessment of `TestConsoleLog.txt` in `Another M33`, rather than
implementation changes. The source log and viewer were left untouched. No
runtime source was changed during this review.

## Findings

The 762-line appended log contains six recorded instances of
`OSError(22, 'Incorrect function', None, 1, None)` and 102 reports of
`AttributeError: 'Scene' object has no attribute 'frelled_project'`.
There are 34 explicit Project management draw failures and 108
`lost sys.stderr` messages. These are repetitions of two related failures,
not 108 independent defects.

The primary problem is in the new logging implementation. `diagnostics.start()`
redirects OS descriptors and standard handles into pipes. A native Windows launch
has Python `_WindowsConsoleIO` streams, which retain console-specific behaviour
and fail when used with those redirected descriptors. The earlier automated
checks redirected output to files, where Python uses a different raw stream.
They therefore missed this launch mode. Microsoft's
[WriteConsole documentation](https://learn.microsoft.com/en-us/windows/console/writeconsole)
explains the console-handle restriction. Python's
[PEP 528](https://peps.python.org/pep-0528/) describes its Windows console streams.

An isolated native-console Blender probe confirmed that stdout/stderr both use
`_WindowsConsoleIO` and work before diagnostics starts, then both raise the exact
logged error afterwards. Restoring a saved logging-enabled choice opens the
diagnostic file, then fails while printing its location in
`diagnostics.set_logging()`. This exception escapes `blender_controls.restore()`
and `viewer.register()`. The probe's `viewer._registered` remains false and
`Scene.frelled_project` is absent. See
[the native-console results](BLENDER_CONSOLE_NATIVE_PROBE.json).

That explains the secondary management errors: registration of project-folder
settings occurs later than diagnostics restoration, so the startup exception
prevents that property from being installed. The log's broken stderr stream
also obscures ordinary tracebacks. An existing viewport can remain usable while
some controls are only partially initialised. These messages should be resolved
even though they did not terminate Blender.

The notice that `Blender_27x` preferences were registered previously is
informational. The launcher reapplies the bundled 2.7 keymap, which can already
be active. Saved-file and session-recovery messages are also normal. This log
contains no separate FITS/WCS warning category requiring scientific investigation.

## Feasibility and recommended scope

Both real failures are feasible to address within the diagnostic/startup code:

1. Make Python output streams compatible with pipe capture in a real console,
   preserving/restoring the originals and handling encoding. Validate native
   console, redirected/background, Unicode output, logging on/off, shutdown and
   console visibility changes. Reopening Python streams around descriptor
   redirection is a candidate approach, not a validated fix from this assessment.
2. Complete essential viewer registration before restoring optional logging,
   and prevent diagnostic activation/output failures from aborting startup.
   Ensure logging failures leave a usable warning message and a recoverable
   registration state. Guarding panel drawing alone would hide the consequence.

The keymap notice can be tidied separately if desired, but it is not a functional
priority. Native console capture needs the first attention. No production fix
was attempted, and no new scientific/storage regression was run for this review.
The probe used isolated preferences, temporary output/repository paths and an
empty factory scene, without opening or saving the user's M33 viewer.
