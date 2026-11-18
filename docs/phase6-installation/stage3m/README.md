# Stage 3M — installed science, animation and activation recovery

**18 November 2026. Windows and native Mint pass all 131 closeout assertions.
Stage 3 is complete for its agreed scope and ready for Stage 4.**

The [accepted native assessment](NATIVE_RESULT_2026-11-18.md) records the returned
report, image review, preservation checks and the closeout decision.

This addresses the two items in the [Stage 3L native assessment](../stage3l/NATIVE_RESULT_2026-11-18.md).
Earlier Windows/Mint lifecycle, scientific parity and Qt results remain accepted.
The new check uses a fresh isolated extension profile and the unchanged 22
non-Qt wheels from Stage 3C. It does not repeat the full regression or earlier
empty-viewer lifecycle suites.

## Installed science and the reproduced animation defect

The installed viewer loads a small synthetic 6 × 10 × 12 FITS cube through
`jobs.start_job` and the real contained exporter. A whole-cube peak map is
generated through the ordinary map implementation. Its packed float texture,
decoded using its recorded scale and origin, agrees with an independent NumPy
maximum of the FITS channels. The supported `saving.save_project` route saves
the cube, map and a marker. The generated project launcher reopens them with
the installed runtime and resolves the saved scalar images.

The initial actual-worker run reproduced a defect: animation preparation saved
a copy using a source-named viewer. Its save-post callback rewrote the original
project's installed launcher to a nonexistent `Open_FRELLED_v6.0.0_dev.cmd`
beside the installed extension. The two frames rendered, but reopening failed.
The [pre-fix receipt](evidence/reproduced/pre-fix-receipt.json) and
[overwritten launcher](evidence/reproduced/overwritten-launcher.cmd) retain this
failure. This was within the requested installed-animation integration scope.

The [animation client](../../../FRELLED%206/frelled_animation/client.py) now
passes the installed extension identity into its child request. Its disposable
worker preferences register that extension's repository. Installed workers read
those prepared preferences instead of discarding them with factory startup.
The [worker](../../../FRELLED%206/viewer/display_animation_worker.py) resolves
viewer and animation helpers through the installed namespace. The source route
retains its source namespace and factory startup. Installed prepared snapshots
also avoid adding a development source locator.

The final run prepares and renders two 160 × 120 PNG frames through the maintained
`client.Job`/`client.run` graphics-worker route. Both worker results identify the
installed viewer file and namespace. The captured actual spawn commands identify
the installed worker script. Preparation preserves the original reopen launcher
byte for byte. Frame dimensions, differing image contents, zero additional FITS
exports and disposal of transient worker configuration/output are checked.
This does not validate every animation product, sequence or standalone command.

## Recovery contract

Viewer activation now keeps a transaction for module registration. On an exception
it calls the reached modules' cleanup functions in reverse order, continues past
cleanup errors, and restores registration resources: RNA properties/classes,
handlers, known timers, keymap entries, file-menu drawing and native panel polls.
Panel originals are recorded before any panel is removed. It does not save or
rewrite an unopened science project as part of recovery.

If rollback completes, activation can be retried. If cleanup itself fails, the
process retains an error and refuses further activation until Blender restarts.
This conservative boundary avoids assuming that unobservable resources, such as
draw handles, were released after an unexpected cleanup exception. The wrapper
removes its pending load hook after activation failure.

Profile startup records a readable failure before opening the project. A startup
error dialog directs the user to the launch log and a fresh Blender process.
After Blender closes, the launcher returns nonzero and records a failed receipt,
even if Blender itself exited normally. A later fresh launch can reopen the
original project. The dependency preflight remains unchanged.

## Actual Windows results

The final r7 harness passes **131 assertions**:

| Scope | Assertions |
| --- | ---: |
| Background partial-registration failures, clean retries and cleanup-error refusal | 44 |
| Same faults in GUI Blender, including draw-handle/keymap/native-panel inventories | 44 |
| Installed FITS, peak map, supported save and two real worker frames | 24 |
| Actual project launcher refuses controlled activation failure, preserving files | 7 |
| Original launcher reopens cube/map in a fresh process | 12 |

Injected failures occur after the first class, particle registration, native panel
filtering, save hooks and final activation. Each clean case returns the checked
resource inventory to its baseline, then registers and unregisters successfully.
A separate cleanup exception tests continued cleanup and refusal of another retry.
The GUI test includes particle/vector/flux/selection draw handles. The controlled
launcher failure leaves `bpy.data.filepath` empty. Project, launcher and workspace
bytes survive both refusal and reopening.

See the [summary](evidence/summary.json), [full receipt](evidence/receipt.json),
[complete report/logs](evidence/WINDOWS_STAGE3M_CLOSEOUT_REPORT.txt),
[background recovery](evidence/recovery.json), [GUI recovery](evidence/recovery-gui.json),
[first run](evidence/first.json), [refusal](evidence/refusal.json),
[reopening](evidence/reopen.json), and worker
[preparation](evidence/animation-prepare.json)/[rendering](evidence/animation-run.json).

Normal preferences, 158 checked stock/established package metadata files and
predecessor bundles remained unchanged. The longest anticipated scientific
path was checked as 207 characters before execution. Ordinary generated paths
stay beneath the short beta job root. Wheel extraction retains the isolated
extended-path extension root. No registry, system Python, PATH or release pin
changes were made. The final [process inventory](evidence/remaining-processes.json)
contains no test Blender process. Retained jobs and dependencies were not cleaned up.

A separate two-frame [source-animation compatibility check](evidence/source-animation.json)
passes **11 assertions**, using the established Blender executable with fresh
isolated user resources. It retains the source namespace and worker origin,
renders two differing frames, and removes its transient resources. Normal
preferences and 118 established metadata files remain unchanged. This is a
small compatibility check, not another full animation regression run.

The [first screenshot](evidence/first-viewer.png) catches shader compilation.
The [reopened screenshot](evidence/reopen-viewer.png) shows the cube and coloured
peak map with the selected outline. Both [first](evidence/tiny_0001.png) and
[second](evidence/tiny_0002.png) animation frames were visually inspected and differ.
The initial observer's early Astropy import, a case-insensitive test-folder
collision and assumptions about log text/lazy image loading were corrected in
the harness. These did not require viewer or display-default changes.

## Retained offline Mint handoff and acceptance

The ZIP is `../Beta Release Testing/Packages/FRELLED_Linux_Stage3M_Closeout_r1.zip`
(800,757 bytes). SHA-256:

`443a3e9558381c7438dd556b49566ca32c2b34e9f7a8e4e4e7697effa879694b`

Its [receipt](evidence/linux-x64-r1.json) and [manifest](evidence/linux-manifest.json)
are retained. ZIP CRCs and all 221 payload hashes passed verification. The payload files
are [identical](evidence/source-parity.json) to the passing Windows r7 harness.
Only the platform wheel manifest differs. No new wheel download is needed.

To run it on Mint, the new extracted folder sits beside the retained Stage 3L
and Stage 3C folders. From that folder:

```sh
python3 RUN_CLOSEOUT_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

The [included instructions](INSTRUCTIONS.txt) describe the optional predecessor
paths and result files. The runner uses a new job and preserves the old bundles.
The returned report, two viewer screenshots and two frame PNGs have now been
assessed. All 131 assertions pass, matching Windows. The manifest and 176 checked
runtime files match, and the images were reviewed. Preferences, 36 checked stock
metadata files and prior bundles are unchanged. Owned trees exited empty.
The [native assessment](NATIVE_RESULT_2026-11-18.md) completes Stage 3. The
[Stage 4 handoff](../STAGE4_HANDOFF.md) is ready for the next conversation.

Qt 6.9.3 remains an experimental Mint result. Accepted Qt 6.11.2 pins/support
floors are unchanged. Wider GPU coverage, Mac execution and OS-native dialogs
are explicitly deferred to subsequent beta/platform validation. They are not
claimed as tested here. Linux ownership retains its monitored-limit distinction
and supervisor/`/proc` requirements. Licensing, repeatable user/developer builds,
release packages and RTD remain later stages. Stage 4 has not been started.
