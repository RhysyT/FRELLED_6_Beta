# FRELLED 6 development

Phase 2 is feature complete, as accepted by Rhys on 17 October 2026. This folder
is the maintained development checkout for the remaining phases. Keep editing
this checkout and record meaningful changes with Git rather than making numbered
copies of the development folder.

## Open FRELLED

Run `Open_FRELLED.cmd`. It opens the current empty template in
`FRELLED 6/FRELLED_v6.0.0_dev.blend`. Select your own FITS data in the viewer.
The launcher enables trusted project startup scripts and selects the Blender 2.7
keymap for the session without saving preferences.

Blender and FITS data are external to this repository. The launcher looks for
Blender in `blender-5.2.1-windows-x64/` beside this README, then in the parent
folder, then on PATH. To use a different installation, set `FRELLED_BLENDER` to
the full path of `blender.exe` (without surrounding quotes in the value).
The existing parent-folder Blender 5.2.1 installation already has the scientific
dependencies. Keep it when cleaning up the parent directory. A fresh Blender
installation needs those dependencies too. Version records and install recipes
are retained in [feasibility/README.md](feasibility/README.md) and
[feasibility/environment/](feasibility/environment/).

## Find the source and documentation

- [AGENTS.md](AGENTS.md): instructions for future development conversations.
- [docs/CURRENT.md](docs/CURRENT.md): accepted state, limitations and next action.
- [docs/BLENDER_WORKFLOW.md](docs/BLENDER_WORKFLOW.md): execution and validation.
- [docs/EVIDENCE_INDEX.md](docs/EVIDENCE_INDEX.md): feature reports and evidence.
- [FRELLED 6/viewer/](FRELLED%206/viewer/): authoritative Python source.
- [FRELLED 6/docs/help/](FRELLED%206/docs/help/): runtime help text.
- [FRELLED 6/docs/](FRELLED%206/docs/): feature designs and validation reports.
- `tools/` and `FRELLED 6/tools/`: development and validation scripts.
- `inventory/` and `FRELLED_v5.0.2_reference/`: preserved legacy source/reference.
- [docs/LOCAL_GIT.md](docs/LOCAL_GIT.md): baseline, copy policy and local workflow.

The original two-level layout is retained to preserve relative source and report
links. Old reports describe their own stage. Some historical links intentionally
refer to omitted FITS data, caches or earlier viewer blends. The copy inventory
records exclusions and unreadable old test directories.

## Local version control

The repository starts on `main` with a Phase 2 baseline commit and the tag
`phase-2-complete`. Both were uploaded on 18 October 2026 to the private
[GitHub repository](https://github.com/RhysyT/FRELLED--6), configured as `origin`.
`main` tracks `origin/main`. From this folder:

```powershell
git status
git diff
git add -- <files-you-changed>
git commit -m "Describe the change"
git push
git log --oneline
```

Generated work products are ignored. The initial commit explicitly retains
existing documentary evidence. Git does not track new files until they are added
and committed. New commits reach GitHub when pushed. Push new milestone tags
explicitly as well. GitHub backs up the committed repository, including its
retained evidence. External Blender, FITS files, `User Stuff/` and ignored work
products need their own backups.
