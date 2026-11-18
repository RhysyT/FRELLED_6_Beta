# FRELLED development instructions

Make only the changes needed for the assigned task. Preserve scientific and
storage behaviour. Report checks actually performed and remaining uncertainty.

Read `docs/CURRENT.md` at the start of a chat. Before running Blender code, read
`docs/BLENDER_WORKFLOW.md`. Find feature evidence through `docs/EVIDENCE_INDEX.md`
on demand, rather than reading the full archive. Historical paths and pending
statements describe their own stage.

Before writing or reviewing technical documentation, help or tooltips, read
`docs/DEVELOPMENT_WRITING_GUIDE.md`. By default add only placeholders for new help
entries, leaving full prose to Rhys. Preserve existing author wording.

Keep external Python source authoritative. Use Blender's bundled Python and
Blender CLI for construction/checks. Normal system Python, Blender preferences
and the operating system configuration are outside an ordinary feature task.

Preserve reference sources and earlier evidence. The compact bundle omits some
historical inputs. Obtain those from the recorded source revision when needed.
Do not infer that every old check can run without external prerequisites.

Use the maintained work-path service for disposable outputs. Installation checks
belong in a separate `Beta Release Testing` folder. Shared image repositories
and project `Assets` folders are durable data, never blanket cache-cleanup targets.
Scripted project saves use `viewer.saving.save_project`. Never load or generate
an 8k image cube. A small synthetic cube or the user's supplied M33/NGC2903 is
sufficient for ordinary checks.

GUI tests of trusted FRELLED templates put `--enable-autoexec` before the blend
path. Prepare and assert isolated user-resource directories first. Do not change
global script trust or save normal user preferences.

Keep Windows command files CRLF and shell files LF. Preserve custom project
launchers, selectable development objects and the session's Blender 2.7 keymap.
Use local Git commits for meaningful versions. Publication, pushes and wider
work require the user's authorised scope. Do not automatically spawn agents,
switch models or create chats.
