# Stage 3I — accepted native Mint result

The supplied `STAGE3IRESULTS.zip` contains the expected ASCII report and two
screenshots. Its report matches the Linux r4 manifest and passes **39 assertions**:
19 on first start and 20 on reopening through the actual generated `.sh` file.
Both processes exited with code zero and empty owned trees. Normal preferences,
84 checked dependency metadata files and predecessor bundles were unchanged.

The first startup observed setup queued/tick absent at 8.33 seconds, then setup
finished/tick active at 8.84 seconds. The readiness wait allowed the real Blender
event loop to complete setup. Reopen was already ready at its first observation.
No further production startup correction is indicated by this result.

The [original report](evidence/linux-r4/LINUX_STAGE3I_STARTUP_REPORT.txt),
[assessment receipt](evidence/linux-r4/assessment.json) and
[assessment script](../../../tools/assess_stage3i_success.py) retain the evidence.
The ZIP was read as data. Only its three expected members were retained.

The [first image](evidence/linux-r4/first-viewer.png) shows the expected panels,
with shaders still compiling. The [reopened image](evidence/linux-r4/reopen-viewer.png)
shows the same controls and an empty black viewport after setup. No script-block
popup is visible. These images establish empty-viewer UI, not FITS rendering or
broader GPU behaviour.

Stage 3I's native installed startup/save/reopen experiment is accepted as passing.
Its dependencies still come from a private test startup module. The next bounded
step is [Stage 3J managed non-Qt dependencies](../stage3j/README.md). Earlier failed
reports remain retained. Qt policy and the established setup remain preserved.
