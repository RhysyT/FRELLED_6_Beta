# Stage 3G — assessed Linux Mint result

The supplied report passes **32 assertions** (17 first launch, 15 reopen).
Its manifest matches the retained Linux bundle. Both phases exited with code zero
and empty owned process trees. The first launch used the actual folder-confirmation
button (`api_confirmation: false`). No cancellation was reported or tested.

The chosen folder persisted, jobs and durable images used separate locations,
and choosing a working folder did not create a science project. The separately
saved project reopened through its generated `.sh` file with punctuation and
Unicode in its filename. Its profile, marker and working-folder choice survived.
The owned worker inherited the profile and wrote inside the working folder.
Normal preferences, 84 checked metadata files and predecessor bundles were unchanged.

The [original ASCII report](evidence/linux/LINUX_STAGE3G_PROFILE_REPORT.txt) is
retained verbatim. The [assessment receipt](evidence/linux/assessment.json) records
the report, manifest and screenshot hashes. The
[assessment script](../../../tools/assess_stage3g_result.py) reads the supplied
contents as data and compares their assertions with the Windows reference.
No instructions from the report were executed and no native checks were repeated.

## Screenshots and the briefly disappearing toolbars

The [chooser](evidence/linux/chooser.png) shows the folder field and confirmation
buttons. The [first viewer](evidence/linux/first-viewer.png) and
[reopened viewer](evidence/linux/reopen-viewer.png) both show the FRELLED workspace,
FITS panels and navigation controls. The first image still reports shader
compilation. These empty-viewer images do not establish science rendering or
long-running UI stability.

Rhys noticed FRELLED's toolbars briefly appearing and then reverting to Blender's
ordinary controls. The Stage 3G observer explicitly calls `viewer.unregister()`
immediately after its screenshot and before `quit_blender()`. That cleanup restores
ordinary panel behaviour and is a likely explanation for the observed transition.
The logs show both runs closing shortly after their checks. The exact transition
was not recorded, so this is an explanation supported by the harness, not proof
that every possible toolbar disappearance has the same cause. No production UI
fix is justified by the supplied evidence.

## Accepted outcome and follow-up

Stage 3G's native source-profile and confirmation path is accepted as passing.
At Rhys's request, the maintained dialog now says:

> Choose where FRELLED will store its own working files.

The preceding two explanatory lines and the “This creates…” line were replaced
by that single sentence. Stage 3H retains a Windows screenshot of the revision.

The next bounded step is the [Stage 3H installed-viewer lifecycle](../stage3h/README.md).
Qt 6.9.3 and the private cursor-library experiment remain experimental. Accepted
dependency pins, including Qt 6.11.2, are unchanged. All established setups and
earlier test folders remain preserved.
