# FRELLED 6 — standing instructions

FRELLED enables interactive exploration and analysis of astronomical FITS cubes in Blender. Port the unreleased FRELLED 5.0.2 development snapshot (Blender 2.79) to Blender 5.2, retaining useful UI/UX and scientific behaviour. Rhys is the original author and an expert in Blender 2.79; explain relevant modern differences plainly.

## Read only what the task needs

- Read [docs/CURRENT.md](docs/CURRENT.md) once at the start of a new conversation. Within that conversation, revisit only relevant sections when they change or needed context is missing after compaction. Do not automatically reload all startup documents after compaction.
- Before running or migrating Blender code, read [docs/BLENDER_WORKFLOW.md](docs/BLENDER_WORKFLOW.md) once per conversation.
- Consult [docs/EVIDENCE_INDEX.md](docs/EVIDENCE_INDEX.md) only for needed historical evidence or legacy source. Follow the relevant link, not every link.
- Do not routinely read all of `inventory/`, `feasibility/`, `tools/`, raw JSON/logs or prior conversations. Search narrowly by feature/function. Detailed reports remain available to any model when relevant; this is a reading policy, not access control.
- Current user instructions and accepted decisions supersede historical hypotheses. Old reports describe their own stage. Do not rerun settled benchmarks without a task-related reason or user request.
- Dated handoff/index archives are historical references, not startup reading. Search a specific topic only when current feature documentation is insufficient. Linking a document does not require reading it.
- Locate code with a narrow search, then read the relevant function or bounded section. Avoid repeated overlapping source dumps and full-file diffs. Expand the read when dependencies or uncertainty require it.
- Keep tool output concise: report check summaries and relevant failures instead of full successful logs. Preserve detailed evidence on disk. Inspect affected panels and the screenshots needed to verify the change, rather than routinely reopening every tab. This does not waive required checks or visual verification.

## Scope and preservation

- Make only changes needed for the request. Fix apparent bugs encountered within that work, inform Rhys if the fix was unrequested, and ask if its scope is doubtful. Report actual validation and remaining uncertainty; do not claim success from an edit alone.
- Never alter `FRELLED_v5.0.2_reference/`, verbatim exports under `inventory/`, supplied FITS data or the external Blender 2.79 installation. Work on new copies for legacy execution/testing. Preserve earlier prototype blends and benchmark evidence.
- External legacy executable (read/use only): `C:\Users\rhysy\Documents\Blender Files\Blender 2.79b\Blender2.79b.exe`.
- This checkout is `FRELLED-dev/`. Continue development here and use local Git commits for meaningful versions. The accepted Phase 2 baseline is tagged `phase-2-complete`. The active public GitHub repository is `https://github.com/RhysyT/FRELLED_6_Beta` (`origin`). The private `FRELLED_6_Development_Backup` repository is archived and must receive no further pushes. Push only within the user's authorised scope. See [docs/LOCAL_GIT.md](docs/LOCAL_GIT.md).
- Blender and FITS data are external to Git. The existing `../blender-5.2.1-windows-x64/` is authorised disposable development infrastructure with scientific dependencies installed. The launcher also accepts `FRELLED_BLENDER`. Do not reinstall dependencies routinely or alter system Python, PATH, file associations or user preferences.
- Phase 3 project storage is on the local `phase3-project-assets` branch. `main` and `pre-phase3-project-assets` retain the preceding version. Do not push this branch without Rhys's request. Read [the current storage report](docs/phase5-developer-tools/stage27/README.md) when changing storage or saves. The Phase 3 report is historical.
- Use `viewer/work_paths.py` for new disposable outputs. The default is `../User Stuff/Testing/`, optionally overridden with `FRELLED_WORK_DIR`. Generated FITS PNG sets are shared through the durable `../User Stuff/Image Repository/` and project `Assets/Cubes/` folders. Other project-owned assets remain in `Assets/`. Only explicitly confirmed Project management operations may relocate/delete shared PNG sets. Never include the durable repository or project assets in blanket cache cleanup. Use `viewer.saving.save_project` for scripted project saves. Adapt historical checks' output paths before running them, and preserve their retained reference fixtures.
- The parent workspace's `User Stuff/` contains Rhys's notes, FITS inputs, legacy reference and backups. Leave it alone unless the task refers to it; its old AGENTS backup is not current instructions. Rhys has completed cleanup outside this checkout. Retained development evidence is inside this repository.
- Never generate or load an 8k test image cube. The prior 8,000-plane test allocated blank geometry/materials only. Use supplied M33/NGC2903 for ordinary checks.
- Consult the  user's [Roadmap.md](Roadmap.md) file only if referenced or requested. Never edit it. Rhys authorises including his existing Roadmap changes in commits without altering their contents.
- If asked to review or write technical documentation (help files and tooltips), use the instructions in [docs/TechGuide.md](docs/TechGuide.md); otherwise do not ingest this file. By default, prepare only placeholder entries for help files and let Rhys fill in the full entries.

## Delivery and continuity

- UI wording and tooltips: use astronomer-friendly terms (for example, "Colour scheme" rather than "Palette"). Put references to other buttons, controls and options in quotation marks. Avoid semicolons unless grammatically necessary or part of a long list; prefer separate sentences or parentheses. Describe what a control does without unnecessary reassurance that it leaves scientific data unchanged. Refer to generated products as "maps" by default, even when they are contours or surfaces. Keep unfinished-feature tooltips marked `PLACEHOLDER` until their functionality is implemented.

- A roadmap is not authorisation to implement every stage. Finish the assigned scope. Use `docs/CURRENT.md` for current progress and next actions.
- Rhys prefers Astra for architecture/visual review and Sol for bounded routine migration. Do not switch models, create conversations or spawn agents automatically. The user chooses the model and task.
- Keep external Python source authoritative. Use Blender CLI/Python for construction/checks; Computer Use is optional for actual UI interaction.
- Preserve selectable objects and selection outlines in development viewers. User launchers preserve saved preferences and explicitly enable trusted project startup scripts. The maintained launcher selects the Blender 2.7 keymap for the session with preference autosaving disabled.
- At meaningful task boundaries, replace superseded entries in `docs/CURRENT.md` rather than accumulating progress narratives. Aim for 600–1,000 words covering current scope, implementation paths, accepted decisions, checks actually run, unresolved cross-cutting limitations and next action. Link feature reports for detail. Preserve displaced history in a dated archive if not already adequately recorded elsewhere. Do not append a transcript or mark untested features complete.
- Keep `docs/EVIDENCE_INDEX.md` a searchable link directory. Store detailed validation and history in feature reports or archives, not in index entries. Archive moves must preserve or rebase relative links.
- Prefer user-initiated new conversations at meaningful scope boundaries, with the compact handoff ready. Do not require a fresh conversation for each small refinement or create one automatically.
