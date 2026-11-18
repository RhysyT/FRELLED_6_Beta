# Stage 3L — accepted native Mint dependency-preflight result

The supplied report matches the issued Linux manifest and passes **143
assertions**: 46 first-start, four controlled-refusal, 44 restored-reopen,
25 cycle and 24 removal checks. Assertion sets match the Windows reference.
The expected failed launch names SciPy, exits nonzero and records a failed
receipt. The project/launcher/workspace bytes remain unchanged. Restoration
allows the original launcher to reopen the project with an active runtime.

Both interactive process trees and the controlled failure tree exited empty.
Preferences, 84 checked metadata files and predecessor bundles were unchanged.
The failure console message contains no traceback. The report records successful
22-package preflight checks on ordinary startup and reopening.

The [original report](evidence/linux/LINUX_STAGE3L_PREFLIGHT_REPORT.txt),
[assessment receipt](evidence/linux/assessment.json) and
[assessment script](../../../tools/assess_stage3l_success.py) retain the evidence.
Only the expected three ZIP members were copied, and their contents were assessed
as data. The supplied screenshot hashes match earlier native empty-viewer images.
They support the expected appearance without adding scientific rendering evidence.

Stage 3L's dependency-refusal/recovery scope is accepted as passing. It does not
cover failures after partial Blender class/handler registration, actual scientific
data processing through the installed GUI, or installed animation rendering.

## Stage 3 closeout scope

Two concrete items remain before a Stage 4 handoff:

1. A focused installed-feature integration check: small FITS load, a real map,
   supported save/reopen, and a tiny animation through the maintained child-Blender
   route. Earlier scientific parity results remain accepted. This checks the
   installed environment and entry points, not the full regression suite.
2. Unexpected activation-failure recovery: establish what happens if registration
   fails after some classes/handlers exist. Currently `viewer._registered` becomes
   true only at the end of registration, while `unregister` returns early when it
   is false. A missing dependency is now handled earlier, but a partial-registration
   failure still requires an explicit supported recovery contract.

Static inspection also shows source-style imports in
`viewer/display_animation_worker.py`. This is a reason to test that installed
entry point, not proof of a reproduced animation defect. No unrequested code fix
or new test package was made during this status assessment.

Qt remains experimental. Broader GPU/Mac/native-dialog scope needs an explicit
tested/deferred disposition. Repeatable distribution builds, notices/licensing
and RTD remain later Phase 6 stages. Stage 3 is still open; no further native
repeat of the completed empty-viewer lifecycle is requested by this assessment.
