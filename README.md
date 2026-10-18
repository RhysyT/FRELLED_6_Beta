# FRELLED 6 development

Phase 2 is feature complete, as accepted by Rhys on 17 October 2026. This folder
is the maintained development checkout for the remaining phases. Keep editing
this checkout and record meaningful changes with Git rather than making numbered
copies of the development folder.

The first Phase 3 change adds project-owned assets and a disposable export index.
It is on the local `phase3-project-assets` branch. The GitHub-backed Phase 2
version remains on `main` and at `pre-phase3-project-assets`.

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
- [Project storage and validation](FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md): Phase 3 implementation and checks.

## Projects and disposable testing

Choose a project with "Define folder" in Analysis → Files. Without a chosen
project, loading display data creates one beneath `../User Stuff/Testing/Projects/`.
Use a folder such as `../User Stuff/Projects/MyGalaxy/` for work you want to keep.
Saving in a folder outside the current project copies its managed assets and
analysis outputs there. Copy or move the whole project folder, including
`Assets`, `Regions` and `Mbspect`, rather than the blend alone. FITS inputs and
the shared FRELLED scripts remain at their selected external locations.

`../User Stuff/Testing/` holds disposable projects, job files and an export index.
The index contains locations, not PNGs. Projects own their PNGs, including copies
of exports reused from another project. Clearing the index cannot remove those
images. Close Blender and its workers before clearing the testing directory,
and retain wanted projects outside it. An optional `FRELLED_WORK_DIR` environment
variable changes this disposable root. Project and scratch paths inside the
development checkout are rejected.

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
git log --oneline
```

Generated work products are ignored. The initial commit explicitly retains
existing documentary evidence. Git does not track new files until they are added
and committed. New commits reach GitHub when pushed. Push new milestone tags
explicitly as well. GitHub backs up the committed repository, including its
retained evidence. External Blender, FITS files, `User Stuff/` and ignored work
products need their own backups.
The current Phase 3 branch is intentionally local. Push it only when Rhys asks
to update the GitHub backup.
