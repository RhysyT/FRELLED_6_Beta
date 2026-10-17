# Author clarifications — 2026-09-05

These follow-up clarifications supersede the provisional classifications in the initial inventory. Source exports remain verbatim.

- Disregard `ConverIsosToVR_OLD.py` and `ConvertVolumeToVR_OLD.py` for feature migration. Their maintained counterparts in the export are `ConvertIsosToVR.py` and `ConvertVolumeToVR.py`. The author referred to the former as `ConverIsosToVR.py`; `ConvertIsosToVR.py` is its actual exported filename.
- Disregard `TEST_ImportRegionsMenu.py` and `TEST_WriteArraySlice.py`. The former was probably an experiment to choose between WCS and Blender/pixel-coordinate imports. The author encountered difficulties waiting for GUI input in 2.79; this history is not evidence that current Blender cannot implement a choice. Preserve the user requirement if useful, not the old experiment.
- Duplicate modal startup may be a historical remnant; no clear ordinary-use failure is known. Do not report it as a confirmed defect.
- Existing saved scenes can intermittently reopen with extremely low FPS. Waiting or restarting sometimes helps. Double-clicking a blend file versus using the usual Blender shortcut appears relevant, but the issue is unstable and difficult to reproduce. Cause unknown; no established causal link to modal duplication.
- Differences between `exec(text.as_string())` and `bpy.ops.text.run_script(ctx)` and other workarounds arose from practical trials. Treat them as behavioural evidence requiring regression tests, not mistakes to remove blindly. New Blender may permit simpler implementations, but that must be demonstrated.
- The project-local portable Blender 5.2.1 is disposable development/test infrastructure. Dependency installation is authorised there. It need not remain a clean redistribution image. The older Blender installation and reference files remain protected.

## Reopen performance experiment

Future UI preference: Rhys wants the Blender 2.7 keymap as the FRELLED default for existing users and astronomers unfamiliar with Blender. Implementation is deferred; the current prototype launcher uses factory startup, so saved user preferences should not be assumed to apply to that launcher.

When a loaded baseline copy is available, record exact executable, launch command, elapsed time since load, active scripts/timers, scene object/material counts, viewport settings and frame-time samples. Compare opening via shortcut-equivalent launch against file-open-equivalent launch; verify Windows file association before attributing differences to Blender. Repeat observations at fixed intervals after loading and across fresh processes. Keep 'not reproduced' distinct from 'fixed'. Do not change the user's file associations as part of this test.
