# Phase 6, Stage 3B — focused Windows/Linux lifecycle checks complete

**16 November 2026: complete for the bounded Windows/Mint lifecycle scope.**
Nine cross-platform groups passed on Windows and all ten groups passed on native
Linux, with zero failures and zero skips in the returned Linux report. All ten
source hashes match the tested handoff and current authoritative source. No code
correction or repeat run was needed after reviewing the native result. Full
scientific workers, animation rendering and macOS remain outside this completion.
The [ASCII test](FRELLED_Linux_Stage3B.txt) and
[instructions](INSTRUCTIONS.txt) remain as reproducible fixtures.

## Implementation and guarantees

[process_tree.py](../../../FRELLED%206/viewer/process_tree.py) dispatches to the
existing Windows backend or the new
[Linux supervisor](../../../FRELLED%206/viewer/posix_process_tree.py). Windows Job
Object setup, immediate process-limit refusal, hidden spawning and ownership
handshake retain their implementation. Linux-specific code never imports `bpy`
or scientific libraries. Unimplemented platforms fail explicitly. This batch
does not claim macOS support.

On Linux, a separate bundled-Python supervisor holds the worker group and watches
a pipe whose write end belongs only to the launcher. Closing the tree or killing
the launcher closes that pipe. The supervisor then kills its worker groups and
owned descendants, reaps them and exits. The worker receives `FRELLED_START`
after the supervisor owns it. Normal exit codes are relayed after cleanup.
The returned Linux process handle represents the supervisor, and animation
ownership records use that supervisor's identity.

Worker sessions use `start_new_session=True`, with closed unrelated descriptors,
through the standard [Python subprocess API](https://docs.python.org/3.13/library/subprocess.html).
Linux [child subreaping](https://man7.org/linux/man-pages/man2/PR_SET_CHILD_SUBREAPER.2const.html)
lets the supervisor adopt and reap orphaned grandchildren. This is local to the
supervisor. It does not change Blender, the user's process limits, cgroups or
system configuration. Group/PID signals require current owned members and
matching process-start identities. Nested FRELLED trees are included through
descendant tracking and subreaping. SIGTERM/SIGHUP trigger supervisor cleanup.
An unresponsive supervisor has a launcher-side forced-stop fallback.

**Linux process limits differ from Windows.** The supervisor samples owned
processes and aborts a job that exceeds its budget. This is a monitored abort,
not an instantaneous kernel refusal of process creation. Short-lived excess
processes may complete between samples. The supervisor itself is excluded from
its worker budget. Linux `counts()` reports observed descendants, with an
observed total rather than Windows' lifetime kernel accounting. Nothing relies
on an exact observed lifetime total in production. POSIX spawned image pools
reserve one additional process slot for their resource tracker. Windows counts
and worker policy are unchanged.

The Linux implementation depends on a functioning supervisor and accessible
`/proc`. Killing that supervisor with SIGKILL independently of the launcher is
outside the established cleanup guarantee. This batch does not provide a
security sandbox or a delegated kernel process controller. These limitations
must remain explicit before claiming production Linux containment.

`External_RenderImages.py` now limits its console-spawn workaround to Windows.
The actual pool still uses guarded `spawn`. No scaling, FITS, encoding or
scientific export algorithms were changed.

The standalone animation client supports explicit Linux Blender paths, the
adjacent Linux development distribution and PATH discovery. Worker temporary
paths include `TMPDIR`. Linux process identity combines boot ID and
[`/proc/PID/stat` start time](https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html).
Missing/zombie processes are dead. Uninspectable identities remain conservative
and retain job evidence. Generated PowerShell launch files and full platform
launchers remain later work.

During validation, the Windows identity helper was found to return creation
tokens for already-exited processes whose kernel objects remained referenced.
It now checks the signalled state before returning a token. This in-scope bug
fix should prevent abandoned-job cleanup from treating those exited processes
as still alive. The Windows Job Object backend itself was unchanged.

## Offline handoff and checks actually run

[build_stage3b_handoff.py](../../../tools/build_stage3b_handoff.py) embeds ten exact
maintained source files with checksums into the ASCII handoff. Extraction uses a
new job, checks safe relative names and hashes, and retains sources/results.
It mirrors checkout depth to preserve `work_paths` containment without changing
that service. The controller parses as Python 3.8 for Mint compatibility. Tests
run in discovered bundled Python 3.13. No network or dependency installation is
required. The earlier baseline probe's output guard also avoids a Python 3.9-only
path method so future baseline handoffs remain compatible with system Python 3.8.

The built handoff was executed through the isolated Windows Stage 2 Blender.
The final local job is
`Work/Jobs/stage3b-handoff-windows/8c65bce0e6cd4f958eeecd7b3420d4d4/stage3b-vfngjigl`.
All **nine cross-platform check groups passed**, with one Linux-only supervisor
signal test skipped. This includes unrelated-process preservation during stop
and close, abrupt owner death, nested owner death, exit codes, kernel cap refusal,
the actual exporter pool function with standard-library tasks, animation cleanup,
explicit executable selection and `/proc` identity-parser/error fixtures.
It verifies the packaging/controller route on Windows, not native Linux.

The [focused Stage 3A Windows checks](../stage3a/README.md) were rerun because
backend dispatch and multiprocessing startup changed. Exact two-worker PNG16
pixels, real Blender launch/release, standalone relaunch, particle I/O, managed
imports, handshake blocking and owner cleanup passed. The protected enumeration
and hashes matched for **296 files** during that run. This snapshot starts after
the intended edits. It verifies the checks did not alter source, the development
blend, established package metadata or normal Blender configuration.

See the retained [handoff checks](evidence/windows-checks.json),
[final embedded source hashes](evidence/handoff-source-hashes.json),
[worker regression](evidence/windows-worker-checks.json),
[preservation receipt](evidence/preservation.json) and [logs](evidence/logs).
Early failures are retained: test assumptions about exact Windows active counts,
querying a closed job and the offline extraction directory depth were corrected.
The exited-process identity failure resulted in the Windows fix described above.
All installation experiments remained under `../Beta Release Testing/`.
No completed extension packaging lifecycle or broad regression/benchmark suite
was repeated. No package, normal preference or supplied input was changed.

## Native Linux result

Rhys returned [LINUX_STAGE3B_REPORT.txt](evidence/LINUX_STAGE3B_REPORT.txt) from
Mint 20.2 x86_64, kernel 5.4.0-132 and glibc 2.31. Blender was 5.2.1 LTS, with
workers running in its bundled Python 3.13.13. The outer `python3` controller
was conda-forge Python 3.13.13. This confirms the controller did not need that
environment's packages for the worker tests. Compatibility with a Python 3.8
controller remains syntax-checked rather than natively exercised.

| Native group | Actual result |
| --- | --- |
| Cancellation, close and unrelated-process preservation | Passed |
| Abrupt launcher death | Passed |
| Nested owner death | Passed |
| Successful and nonzero exit codes | Passed |
| Monitored process budget | Passed. Two processes against a budget of one produced the expected abort |
| Actual exporter pool function with stdlib tasks | Passed. Two pool PIDs and all three fixture results recorded |
| Animation identity and abandoned cleanup | Passed |
| Explicit animation Blender executable | Passed |
| `/proc` identity parsing and conservative failures | Passed |
| Supervisor SIGTERM cleanup | Passed |

The returned [checks](evidence/linux-checks.json) contain no failures or skipped
groups. The [receipt](evidence/linux-receipt.json) records the original report's
SHA-256 and verification against all ten embedded/current source hashes. The
report was treated as data and retained byte for byte. No command from it was
executed, and no completed check was repeated on receipt. Test outputs were
outside Blender at `/home/rhys/Programs/BlenderTests/Beta Release Testing/`.

This supplies native evidence for the documented supervisor, monitored budget,
POSIX resource-tracker allowance and animation identity on this workstation.
It does not establish the same guarantee as Windows' instantaneous kernel cap.

## Remaining scope and next recommendation

Linux scientific workers, full animation rendering and real Blender crash
scenarios remain untested. The offline fixtures kill standalone owners and use
the same maintained backend. Qt on glibc 2.31 still needs its separate dependency
decision. Recommend a bounded offline non-Qt scientific-worker bundle next,
using recorded pins and native import/I-O checks before full integration. Large
wheel transfers need a suitable offline handoff route. Do not silently change
Qt versions or the proposed support floor. Full installed-viewer integration,
platform launchers, working-folder selection and macOS remain later assignments.
