# Stage 23 preparation attempts

The final evidence is the 38-case run with `log_scale: true` recorded in every
capture. Earlier attempts are excluded from the final numerical comparison.

Initial scaffolding needed the tools directory on `sys.path`, an existing project
directory and dictionary access for the live display bounds. The first real FITS
worker launch was denied by the sandbox (`WinError 5`). The authorised external
rerun completed the auto import. These were fixture/setup corrections. No viewer
production source was edited.

The first GUI pass was partly obscured by the side panels and used smaller
particles. Its initial startup also reported a missing saved code root, while the
explicit review script still registered the viewer. A following disabled-autoexec
attempt displayed Blender's script-warning popup and was stopped. The generated
fixture's code-root field was corrected and subsequent runs used trusted startup.
Only the task-owned Blender processes were closed.

A subsequent delivered-project reopen assertion exposed an incorrectly restored
display setting. The background-created fixture had not initialised the modern
transfer-control state before saving. The review now initialises it in preparation,
explicitly enables logarithmic opacity after GUI setup, records/asserts it at every
capture, and stashes the final display settings before saving. All 38 cases were
repeated. The earlier comparison's approximately 49.4% native contrast figure is
superseded by the final approximately 46.2% result. Its GPU result was also excluded
and recomputed.

Raw preparation logs, the earlier GUI-case report and earlier pixel measurements
remain under `%TEMP%/FRELLED-stage23/`. The final working delivery is separate,
under `User Stuff/Testing/Stage23 FITS particles/`. The final trusted reopen passed.
No normal Blender preferences, supplied FITS files, maintained template or production
renderer were changed.
