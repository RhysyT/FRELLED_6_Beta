# Phase 2 local Git baseline — 17 October 2026

**Current destination (15 November 2026):** `origin` is the public
[FRELLED_6_Beta](https://github.com/RhysyT/FRELLED_6_Beta) repository. The private
[FRELLED_6_Development_Backup](https://github.com/RhysyT/FRELLED_6_Development_Backup)
is archived and must receive no further pushes. Earlier sections below describe
historical backup operations. See the [Phase 6 transition](#phase-6-beta-repository--15-november-2026)
for current remote handling.

Rhys accepted Phase 2 as feature complete and requested a local development
checkout before manually cleaning the old workspace. `FRELLED-dev/` is that
checkout. Its `main` branch starts with a baseline commit tagged
`phase-2-complete`. At creation there was no remote. On 18 October 2026 the
baseline branch and tag were uploaded to the private
[GitHub repository](https://github.com/RhysyT/FRELLED--6), now configured as
`origin`. `main` tracks `origin/main`.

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

After committing authorised changes, use `git push` to update the GitHub branch.
Push newly created milestone tags explicitly too. Uncommitted/ignored files and
external Blender, FITS inputs, user notes and project data are outside this GitHub
backup and need separate preservation.

## GitHub backup — 18 October 2026

The destination was checked as private and empty before connecting it. The
initial atomic push uploaded `main` and the annotated `phase-2-complete` tag.
GitHub accepted the legacy reference blend (61.44 MiB) with a large-file advisory.
No Git LFS conversion or history rewrite was performed. Authentication worked
through the existing GitHub CLI login once network access was available. No
credential or global Git settings were changed.

Rhys has completed cleanup outside the checkout and reviewed the ten previously
unreadable Mbspect test directories as disposable. The copy inventory and
`REPOSITORY_CHECK.json`/`REPOSITORY_AUDIT.json` remain historical setup evidence.
The one-time snapshot audits assume their original file set and no remote, so
they are not ongoing functional tests after deliberate repository changes.
Separation of future scratch outputs from retained fixtures/evidence remains
the next maintenance discussion, not part of this backup implementation.

## Phase 3 private backup — 23 October 2026

Rhys declared Phase 3 complete and authorised its GitHub backup with a release
milestone for organisation. Development remains on `phase3-project-assets`, now
backed up to the same private repository. `main` remains at the preceding Phase 2
version. The existing `pre-phase3-project-assets` and `phase3-project-assets-v1`
tags preserve the preceding checkout and initial storage milestone. The annotated
`phase-3-complete` tag identifies the completed Phase 3 backup, including Rhys's
latest roadmap updates committed without editing their contents.

The [Phase 3 release](https://github.com/RhysyT/FRELLED--6/releases/tag/phase-3-complete)
is marked as a prerelease and describes a private backup milestone, not a public
release or installation package. Repository visibility remains private. The
backup contains the committed development source, help, documentation and retained
evidence. External Blender, FITS inputs, user projects and ignored outputs still
require separate preservation as described above.

This was a version-control/documentation task. Existing Phase 3 validation is
recorded in [CURRENT.md](CURRENT.md) and its linked reports. No Blender or
scientific tests were rerun for the backup.

## Phase 4 completion — 3 November 2026

Rhys accepted Phase 4 as complete and authorised a local completion commit followed
by its private GitHub backup. The annotated `phase-4-complete` tag identifies this
checkpoint on `phase3-project-assets`. `main` and earlier milestone tags retain
their preceding versions. The repository was verified private before this backup.

The checkpoint includes particle/vector implementation and retained validation,
Rhys's final particle and region-mapping help, his revised animation example and
animation/HDF5 guides, the accepted feature notes and his Roadmap snapshot. User
documents were preserved as written. The example's executable AST was compared
against its preceding commit and is unchanged by the final wording edits.

Current scope is condensed in [CURRENT.md](CURRENT.md); its preceding detailed
handoff is preserved in [the dated archive](CURRENT_ARCHIVE_2026-11-03_PHASE4.md).
The full regression suite was not rerun for this documentation/backup task.
Feature reports retain the checks actually run and known limitations.

The backup scope remains source, documentation and tracked evidence. Blender,
scientific dependencies, FITS/particle inputs, generated test tables, user
projects and ignored working outputs remain external. Push the development
branch and completion tag together, then verify both remote refs against the
local checkpoint. No merge into `main` is part of this backup.

## Phase 5 completion — 13 November 2026

Rhys accepted Phase 5 and Stage 31 as complete, confirmed that he had finished
his external-file cleanup, and authorised the private GitHub backup. The
annotated `phase-5-complete` tag identifies the checkpoint on
`phase3-project-assets`. `main` and the preceding milestone tags retain their
earlier versions. Repository privacy and GitHub authentication were checked
before preparing the backup.

The checkpoint includes the accepted safety, project-management, shared-image,
component, encoding/loading, catalogue/survey, analysis and recreation work,
Rhys's help corrections, and retained regression/scientific/visual evidence.
His existing Roadmap changes are included without editing their contents.
[CURRENT.md](CURRENT.md) records acceptance and Phase 6 as the next scope. The
[pre-completion handoff](CURRENT_ARCHIVE_2026-11-13_PHASE5.md) preserves the
preceding review state.

Validation remains the [13 November full run](regression-suite/2026-11-13/README.md)
(173 passed, zero failed or blocked, plus 24 browser assertions), the
[three focused additions](regression-suite/2026-11-13/FINAL_CHECKS.md), and the
linked feature reports. The maintained profile now has 176 entries. No Blender
or scientific checks were rerun for this documentation/backup task.

The backup contains committed source, documentation and retained evidence.
External Blender/dependencies, FITS/particle inputs, user projects, repositories
of generated images and ignored working products are outside Git. Earlier
Testing/Temp paths recorded in reports may no longer exist following Rhys's
cleanup. The backup does not promise preservation of those disposable products.

Push the development branch and annotated completion tag atomically, then
compare both remote refs with the local checkpoint. Phase 6 begins with Rhys's
next bounded assignment. Further VR work and other deferred coverage retain
their accepted scope. No merge into `main` is included.

## Phase 6 beta repository — 15 November 2026

Following the release-planning discussion, Rhys renamed the old private repository
to `FRELLED_6_Development_Backup`, archived it, and created the empty public
`FRELLED_6_Beta`. He supplied its URL to make it the destination for ongoing work.
The new repository's public/empty state and the backup's private/archived state
were checked through GitHub before changing the remote.

This checkout keeps its existing development history and `phase3-project-assets`
branch. `origin` now uses `https://github.com/RhysyT/FRELLED_6_Beta.git` for fetch
and push. There is no remaining push destination for the archived backup. Preserve
the six existing milestone tags. The historical local `main` remains at Phase 2
and is not merged or promoted as the beta's default branch. The current development
branch is the beta repository's default branch.

Renaming the beta to `FRELLED--6` is the intended final promotion, rather than
creating a third source repository. That retains beta history, issues and releases.
Update the remote explicitly when that happens. Reusing the original name ends
the old redirect to the archived backup, so historical references to that backup
should use its explicit renamed URL. Any backup deletion remains a separate user
decision.

The first beta publication contains development source, retained evidence,
milestone tags and installation planning. It is not an installable beta package.
External Blender, dependencies, FITS inputs, user projects and ignored outputs
remain outside Git. No application behaviour changed and no Blender/scientific
tests were run for this repository transition. Check remote branch/tag hashes
against local refs after publishing. Push only to the beta within Rhys's scope.
