# Stage 3I — queued setup and runtime-readiness follow-up

The supplied [Linux r3 report](evidence/linux-r3/LINUX_STAGE3I_STARTUP_REPORT.txt)
matches the issued package manifest. Eleven registration/profile checks passed,
then the test failed before saving. Its diagnostic observation is decisive about
the observed state: **setup registered, tick absent, load handler present**.
At that observation 8.47 seconds had elapsed since the observer first saw the
opened viewer. No exception from setup appears in the log. The report does not
establish whether setup would have completed if the observer had allowed more
event-loop iterations instead of failing and quitting.

The [assessment receipt](evidence/linux-r3/assessment.json) retains the supplied
bytes and records that saving/reopening were not attempted. Preferences,
84 metadata files and predecessor bundles were unchanged. The process exited
with code zero and its owned tree was empty. The report was assessed as data.

## Correction to the test

The prior observer assumed that three elapsed seconds after file opening meant
runtime setup was complete. That assumption is unsafe when shader compilation or
other startup work blocks/delays Blender's event loop. The new observer checks
actual readiness: setup must no longer be queued and the recurring tick timer
must be registered. It polls at half-second intervals and records the observed
setup/tick/handler states. If readiness is absent for 60 seconds after the first
opened-state observation, it fails with the observations intact. It does not call
setup or register the missing tick itself during ordinary testing.

No production viewer change was made in this batch. The earlier activation-order
change remains retained, but r3 does not confirm it solved the original failure.
The current change should avoid a premature test failure. If Linux setup really
fails to complete, the timeout will expose that separately.

## Controlled reproduction and validation

Windows harness r9 ran with the explicit test-only `--delay-setup` fixture.
After opening each viewer it removes the current runtime timers, then queues
the real `viewer.runtime.setup` callback six seconds later. This option is absent
from the normal Linux command. Blender's event loop must execute the real setup.
The observer never manually calls it to pass readiness.

Both phases recorded 13 observations. The first changed from setup queued/tick
absent at 3.18 seconds to setup finished/tick present at 9.28 seconds. Reopen
changed from the same pending state at 3.14 seconds to ready at 9.24 seconds.
The old immediate assertion would have rejected each first observation. The
updated observer waited, then passed **19 first-start and 20 reopen assertions**.
Both owned process trees exited empty. Preferences, 88 metadata files and
predecessor bundles were unchanged. No Stage 3I Blender/Python processes remained.
See the [controlled-result receipt](evidence/followup-r4/verification.json).

All 217 Windows/Linux payload files match. The new ZIP passed the stage-root
assertion and its 218 member CRC/hash checks. The previous actual-extraction
check and builder guard remain applicable. No settled FITS, Qt, lifecycle or
full regression suite was repeated.

## Native handoff

The current package is
`../Beta Release Testing/Packages/FRELLED_Linux_Stage3I_Installed_r4.zip`,
789,408 bytes (about 771 KiB). SHA-256:
`5c1e4e055071f0a23bb0c9c8d9e71da22b0012049c5e1ca41511e0188655e431`.
It extracts beneath `FRELLED_Linux_Stage3I_Installed_r4`.

To check normal startup, extract beside the retained Stage 3H folder, preserving
all earlier jobs/dependencies. From the new directory:

```sh
python3 RUN_STARTUP_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

No clicks or special delay flag are needed. The useful return files remain
`LINUX_STAGE3I_STARTUP_REPORT.txt`, `first-viewer.png` and `reopen-viewer.png`.
Native Linux confirmation is pending. The established setup and experimental
Qt policy remain preserved. Further Phase 6 integration waits for this result.
