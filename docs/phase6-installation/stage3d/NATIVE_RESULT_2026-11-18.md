# Stage 3D — native Mint result and next-conversation handoff

**18 November 2026: the private cursor follow-up passed on Linux Mint. Rhys
reports that the spectrum window appeared and looked entirely normal. Stage 3D's
bounded Qt compatibility experiment now has passing Windows and Mint evidence.
Release dependency policy and full-viewer integration remain open.**

## Assessment

The [submitted report](evidence/LINUX_STAGE3D_CURSOR_REPORT.txt) is retained with
its exact bytes. The [assessment receipt](evidence/linux-cursor-receipt.json)
records its SHA-256 and validation. Its manifest and cursor-package provenance
match the prepared bundle. The report identifies Blender 5.2.1 LTS and bundled
Python 3.13.13. Both driver and native worker exited with code zero.

The X11 plugin's dependency check reports no missing libraries. It resolves
`libxcb-cursor.so.0` to the new test job's private `lib` directory. The actual Qt
platform was **xcb**, rather than offscreen. This supports the earlier diagnosis:
supplying the missing library privately removed the observed desktop blocker.

The [native result](evidence/linux-native.json) reports passing controls, region
state, Y limits, aspect, QtAgg drawing, PNG/PDF exports, the actual Save As route
with a substituted file choice, and Qt-managed file chooser show/cancel. The
earlier Mint report separately established matched 6.9.3 imports and offscreen
checks. The test uses the unchanged spectrum window and small synthetic entries.
It does not cover FITS extraction or a full Blender-to-spectrum user workflow.
OS-native dialogs remain untested.

Rhys also noticed a much smaller window for a fraction of a second, and clarified
that its contents may have been mistaken. The probe creates one spectrum window
and deliberately shows then immediately rejects a Qt-managed file chooser. This
is the likely explanation. The report does not identify that transient window,
so no second-spectrum defect is established. No runtime change is warranted by
this observation. Rhys's visual feedback is the Mint layout evidence. The saved
Mint screenshot is referenced by the report but has not been transferred or
independently inspected here.

All recorded preservation checks passed: normal preferences, 36 selected stock
Blender metadata files, nine selected files in the previous Qt site, and both
earlier bundles were unchanged. No OS package was installed. The follow-up uses
child-only library lookup and the maintained bootstrap/process ownership service.
No completed science, packaging, lifecycle or benchmark suite was rerun during
this assessment. No viewer source, UI, algorithm, blend or release pin changed.

## Handoff for the next conversation

Continue in `FRELLED-dev`, on `phase3-project-assets`. Local commits are authorised.
No push is authorised. The established Blender/FRELLED setup, normal preferences,
protected legacy sources, supplied FITS and durable image assets remain protected.
Installation experiments and transferable bundles belong beneath the parent
`Beta Release Testing` folder. The Mint workstation has no outside network.
Rhys can transfer ZIPs by USB and run a short command, then return an ASCII report.

Stages 3A, 3B and 3C have their bounded runtime, lifecycle and non-Qt worker evidence.
Stage 3D now adds tested **PySide6 Essentials/shiboken 6.9.3** on Windows and Mint,
with a private Ubuntu `libxcb-cursor0` 0.1.1-4ubuntu1 library for Mint's X11 plugin.
The accepted **6.11.2** release pins are unchanged. Their audited Linux wheels need
glibc 2.34, while this Mint host has 2.31. The 6.9.3 candidate's wheels target 2.28.
Passing this experiment does not choose an older Qt maintenance policy, lower
the supported OS floor or authorise changing release pins.

The recommended next bounded assignment is an isolated full-viewer startup and
real FITS-to-spectrum integration probe for Linux. First distinguish how the
tested candidate is carried into that experiment from the eventual release Qt
and native-library policy. A proposed release policy should be made explicit for
Rhys's decision before production pins or support promises change. Candidate
integration may remain experimental. No repeat of the completed Qt import,
offscreen or synthetic-window probe is needed without a relevant change.

The next probe should address actual Blender/viewer startup, launching the owned
Qt worker from a real extraction and cancellation/closure in that integrated
workflow. OS-native file dialogs, animations, platform/project launchers, first-run
working folders, installed extensions and macOS remain separate outstanding
scopes. This handoff does not authorise implementing all of them.

Retain the extracted `FRELLED_Linux_Stage3C`, `FRELLED_Linux_Stage3D_Qt` and
`FRELLED_Linux_Stage3D_Cursor` folders and their jobs. The successful cursor job is
`stage3d-cursor-02tvfmhd`, reusing Qt job `stage3d-qt-fde88nis`. Its screenshot and
exports are under `native/`. Downloads and large archives remain outside Git.
The [Stage 3D report](README.md), [initial diagnosis](NATIVE_CURSOR_2026-11-17.md),
[current handoff](../../CURRENT.md) and
[Installation Roadmap](../../../Installation%20Roadmap.md) provide the relevant
continuation links. No new Linux test is requested at this boundary.
