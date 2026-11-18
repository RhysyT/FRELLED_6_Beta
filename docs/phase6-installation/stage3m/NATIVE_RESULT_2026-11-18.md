# Stage 3M — accepted native Mint closeout

The returned `STAGE3MResults.zip` passes assessment against the issued r1 Linux
manifest. All **131 assertions** pass, with the same assertion sets as Windows:
44 background recovery, 44 GUI recovery, 24 installed science/animation,
seven controlled activation-refusal and 12 fresh-reopen checks.

The [assessment receipt](evidence/linux/assessment.json),
[parsed result](evidence/linux/receipt.json),
[original report/logs](evidence/linux/LINUX_STAGE3M_CLOSEOUT_REPORT.txt) and
[assessment script](../../../tools/assess_stage3m_success.py) retain the evidence.
The ZIP contains exactly the five expected members, with valid CRCs. Its contents
were read as data. No supplied code was executed. The manifest hash matches the
issued package, and all 176 checked runtime files match this checkout.

## Required behaviour

The installed viewer loads the tiny FITS cube through the real exporter,
generates a peak map matching independent FITS arithmetic, saves through the
supported route and reopens the saved cube/map through its original `.sh`
launcher. The two actual child-Blender commands identify the installed worker
and the recorded executable, `/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
Both preparation and rendering retain installed module identity. Preparation
preserves the original launcher. The returned PNGs are independently confirmed
as 160 × 120 and visibly different.

Injected registration failures recover in both background and GUI Blender.
Clean rollback allows retry. A cleanup exception blocks retry until restart.
The actual project launcher reports the controlled activation failure with
exit code 1 and a failed receipt, leaving the project unopened. A fresh process
then reopens the original project with exit code 0. Project, launcher and
workspace bytes remain unchanged. All three owned process trees exit empty.

Normal preferences, 36 checked stock metadata files and predecessor bundles
remain unchanged. The two animation jobs remove their transient resources.
The animation exit logs contain Blender's two-allocation diagnostic (under
1 KiB), with normal exit status and passing cleanup checks. It does not establish
a FRELLED process leak or an additional closeout failure.

## Visual assessment

The [first viewer image](evidence/linux/first-viewer.png) was captured while
Eevee compiled shaders. It shows the selected region and loading controls but
does not establish the completed cube appearance. The
[reopened viewer image](evidence/linux/reopen-viewer.png) shows the cube, coloured
peak map, axes and orange selection outline. The
[first frame](evidence/linux/tiny_0001.png) and
[second frame](evidence/linux/tiny_0002.png) show the expected change in appearance.
All four images were inspected. No display-default change is needed.

## Closeout decision

**Stage 3 is complete for the agreed Windows/Mint portability and installation
scope, and ready for Stage 4.** Both remaining Stage 3L closeout items now have
passing Windows and native Mint evidence. No new runtime fix or repeat test was
needed after receiving the Mint result.

Qt 6.9.3 remains experimental on this Mint system. Accepted 6.11.2 pins and
support floors are unchanged. Wider GPU coverage, Mac execution and OS-native
dialogs remain explicitly deferred to beta/platform validation. Linux process
limits remain monitored and require the supervisor and `/proc`.

Stage 4 has not started. The [Stage 4 handoff](../STAGE4_HANDOFF.md) identifies
the next bounded packaging assignment and decisions still needed. No release
package, licence choice or publication is implied by Stage 3 acceptance.
