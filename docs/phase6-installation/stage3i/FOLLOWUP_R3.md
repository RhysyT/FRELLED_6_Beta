# Stage 3I — Linux r2 failure and r3 follow-up

The supplied [Linux r2 report](evidence/linux-r2/LINUX_STAGE3I_STARTUP_REPORT.txt)
matches the issued package manifest. It passed 15 assertions, including installed
registration, profile/workspace/keymap retention, supported save and installed
launcher creation. It then failed `runtime remains active`: the recurring
`viewer.runtime.tick` timer was not registered. Reopen was never attempted.
Both the child exit code and owned-tree cleanup passed. Normal preferences,
84 metadata files and predecessor bundles were unchanged.

The [assessment receipt](evidence/linux-r2/assessment.json) preserves the supplied
bytes and records the failure without treating the report as instructions.
There is no timer traceback in the supplied log. Its absence does not establish
the precise cause of the missing timer.

## Targeted startup change

The installed route previously enabled the wrapper and immediately loaded the
file. Viewer activation could first occur inside the wrapper's `load_pre` handler,
adding viewer load handlers and timers during the load operation itself.
The launcher now calls the wrapper's activation/pre-load preparation immediately
after `addon_utils.enable` returns, before invoking `open_mainfile`. At that point
Blender has left its restricted extension-registration context. This cancels the
pending activation timer and registers the viewer/load handlers before file-load
dispatch. The wrapper's existing pre-load hook remains available for later loads.

This addresses a lifecycle-ordering weakness consistent with the failure. Native
Linux confirmation is pending. The observer now checks the runtime timer before
saving as well as afterwards, checks the load handler, and records setup/tick/
handler observations. It does not restart a missing timer to make the test pass.

## ZIP directory correction

Both Stage 3H and 3I builders reused `name` for a copied README destination. That
overwrote the intended archive root with `README.txt`. Rhys reported the extracted
directory as “RENAME.txt”. The builders now use a separate destination variable
and assert that every ZIP member is beneath the stage-named folder.

The new Linux archive was actually extracted into a fresh beta job. Its sole
root is `FRELLED_Linux_Stage3I_Installed_r3`. All 217 payload hashes matched.
The longest extracted path was 187 characters. Earlier archives remain untouched.
Future packaging checks should explicitly verify the root directory as well as
member hashes. Manually renaming the previous folders was appropriate and did
not cause this runtime failure: their manifests verified and startup reached save.

## Checks and handoff

Windows harness r8 passed **39 assertions**, including the added before-save
timer and handler checks in both phases. Both owned process trees exited empty.
Preferences, 88 metadata files and bundles were unchanged. Final enumeration
found no Stage 3I Blender/Python processes. The first screenshot shows the expected
panels. The reopened image displayed inconsistently in the review tool, but its
saved PNG is byte-identical to the first screenshot (SHA-256
`56e2c8cb6f94ac12ccea5aaec56789eba467c1651b911871924f4a9ae010a609`).
This is a preview limitation rather than evidence of a blank saved capture.

The [verification receipt](evidence/followup-r3/verification.json) records parity
between all 217 Windows/Linux payload files and the actual extraction check.
No completed FITS, Qt, worker or full regression suite was repeated.

The corrected package is:
`../Beta Release Testing/Packages/FRELLED_Linux_Stage3I_Installed_r3.zip`
(789,122 bytes, about 771 KiB). SHA-256:
`119826df91a47794f69232a235d81bb9cba8e8fcab67790c2b254981b4b332be`.

To test the correction, extract beside the retained Stage 3H folder. From the new
stage-named directory, use the same command:

```sh
python3 RUN_STARTUP_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

No clicks are needed. The report and two screenshots remain the return files.
This uses a fresh test job and preserves the failed r2 job and established setup.
Qt remains experimental. Further Phase 6 integration waits for this native result.
