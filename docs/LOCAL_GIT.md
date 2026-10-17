# Phase 2 local Git baseline — 17 October 2026

Rhys accepted Phase 2 as feature complete and requested a local development
checkout before manually cleaning the old workspace. `FRELLED-dev/` is that
checkout. Its `main` branch starts with a baseline commit tagged
`phase-2-complete`. No remote is configured and nothing has been uploaded.

## Included files and layout

The copy inventory contains 5,197 files (275.6 MiB before the new repository
documentation). Every copied file was compared with its source using SHA-256.
The original layout is preserved: project-wide `docs/` and `tools/`, plus
`FRELLED 6/viewer/`, `FRELLED 6/docs/`, `FRELLED 6/tools/` and the empty current
template. This avoids a broad rewrite of developer scripts and report links.

The checkout also retains `inventory/` exports, legacy reference source/help and
reference blends, feasibility reports, MIRIAD comparison text/source, synthetic
sample documentation, validation reports, screenshots, and historical work
scripts. `AGENTS.md`, `Notes.txt` and `Roadmap.md` were copied. The roadmap and
notes were not edited or used to infer further implementation work. Runtime help
was copied unchanged. Nothing in the original workspace was deleted or edited.

Excluded content includes Blender itself and its download archive, FITS files
(including synthetic inputs), MIRIAD input cube directories, Python caches,
scalar arrays, EXR data, generated slice images and texture directories, viewer
and survey caches, catalogue job/import/link output directories, temporary
Blender configurations, saved science/test viewers and their backups, old backup
folders and archives. The current empty viewer and the protected legacy reference
blends are retained. User-created test-project outputs and `User Stuff/` were
not copied. These exclusions are selections for this development checkout,
not statements that the original files should all be deleted.

[REPOSITORY_SNAPSHOT.json](REPOSITORY_SNAPSHOT.json) lists copied files with their
original hashes and records excluded files/directories. Twenty old test
directories were initially inaccessible. A permitted retry recovered 162 files
from 10 of them. Ten directories remain unreadable even outside the sandbox:
five AGES `checks-*`, three spectral-extraction `delivery-*`, and two
spectral-measurement failure-reporting `check-*` directories. Their contents are
not represented in the checkout. They remain untouched in the original
workspace. Preserve them if complete raw evidence is wanted during cleanup.
The retained feature reports and readable evidence were
copied. Historical links to omitted products remain historical references rather
than promises that every old benchmark can run without external inputs.

## Relocation changes and validation

Only five existing text files were changed in the copy: `AGENTS.md`,
`docs/CURRENT.md`, `docs/BLENDER_WORKFLOW.md`, `docs/EVIDENCE_INDEX.md` and the
maintained viewer launcher. The previous current handoff is archived alongside
the new one. No viewer Python or help content was changed, and the current
template remains byte-identical to its source.

The launcher no longer needs a hard-coded user-specific Blender path. It honours
`FRELLED_BLENDER`, then checks the adjacent/parent external Blender distribution,
then PATH, and gives an error if it cannot find the executable. The root
`Open_FRELLED.cmd` delegates to it. Saved viewer launchers continue using the
existing delegation mechanism.

`tools/check_local_repository.py` ran successfully in background Blender 5.2.1
against the copied template, using an isolated existing configuration directory
and disabling preference autosaving. It ran the actual embedded startup, checked
that imported viewer modules resolve under this checkout, checked that the empty
template has no FITS/project paths or generated objects, resolved all 19 help
routes, imported eight scientific dependency packages, parsed all modern viewer
Python files and verified copied hashes except the five planned text edits.
[REPOSITORY_CHECK.json](REPOSITORY_CHECK.json) records the seven check groups.
The test did not save the blend or preferences. No new GUI, scientific-parity or
performance suite was run for this filesystem/version-control task.

The final repository audit checks source preservation, documented exclusions,
local documentation links, ignored runtime products, tracked file content and
Git integrity. Its results are in [REPOSITORY_AUDIT.json](REPOSITORY_AUDIT.json).

## Continuing development

Open this folder as the project for future development conversations. Edit the
authoritative external Python and documentation here. Use `git status` and
`git diff` before committing, then `git add -- <chosen-files>` and
`git commit -m "Describe the change"`. Use `git log --oneline` to browse history.
The baseline tag is a stable reference for later comparisons, for example
`git diff phase-2-complete -- "FRELLED 6/viewer"`.

`.gitattributes` normalises repository text while retaining Windows command-file
line endings. Repository-local Git settings leave existing working-copy line
endings alone and enable long paths. No global Git configuration was changed.
The baseline explicitly tracks retained evidence under `work/`; `.gitignore`
ignores new files there. Deliberately archive new evidence under `docs/`, or add
specific evidence files with `git add -f`. Keep FITS, Blender, generated arrays,
science/project output and preferences outside routine commits.

GitHub setup is deferred. Git and the `phase-2-complete` tag protect committed
history against rejected edits, but an independent backup is still needed to
protect against loss of this disk. Keep the external Blender installation and
desired FITS/project data when cleaning up the original workspace.
