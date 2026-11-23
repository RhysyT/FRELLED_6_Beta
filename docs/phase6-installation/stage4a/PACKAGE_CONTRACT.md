# Stage 4A — user and developer package contract

18 November 2026. This records the agreed package design. The
[Stage 4B report](../stage4b/README.md) now supplies implementation and validation
results. Stage 3's accepted Windows/Mint evidence retains its recorded scope.

## Decisions and boundaries

Rhys authorises GPL-3.0-or-later for FRELLED's release code. Preserve inherited
copyright and licence notices. Applying the licence files and completing the
redistribution inventory belong to package implementation. This decision does
not relicense third-party code, documentation or artwork.

Use matched **PySide6 Essentials/shiboken 6.9.3** for the first limited-beta
candidates. This follows Rhys's preference to retain his tested Mint setup.
**The final Qt policy is deferred to actual limited-beta results**, including
newer Linux systems. A separate newer-Qt download remains an option if evidence
justifies it. Do not implement automatic OS-based Qt selection or maintain two
dependency variants now. Qt 6.9 is outside standard upstream support. See the
[Qt and licensing assessment](QT_AND_LICENSING.md).

Keep Blender 5.2.1 and its Python 3.13.13 baseline. Reuse stock NumPy 2.3.4 and
OpenImageIO 3.1.13.1. Carry forward the 22 non-Qt wheels from Stage 3C, including
astropy-healpix 2.0.1, plus the two matched Qt wheels. Never resolve to latest
versions during installation. The installed development environment stays intact.

The initial candidates are Windows x64 and Linux x64. Mint 20.2/glibc 2.31 with
native X11 has evidence. Newer Linux desktops remain beta targets, not a general
support claim. The Qt wheel's glibc 2.28 tag alone is not the application's OS
minimum. Blender, other wheels, GPU/driver and native-library requirements also
apply. macOS implementation and testing are optional separate work. Do not issue
a Mac user candidate merely because matching wheel metadata exists.

## Downloads and package identity

Provide one recommended setup download per initial platform. Each setup ZIP has
one enclosing folder with exactly the same stem as the ZIP. Inside it is a real
Blender extension ZIP, the isolated setup/start route and brief instructions.
The enclosing setup ZIP itself is **not** the file Blender installs as an add-on.
This avoids implying that installation in ordinary Blender preferences is the
validated route.

Proposed first-candidate names, subject to pinned Blender manifest validation:

| Artifact | Name |
| --- | --- |
| Windows setup | `FRELLED-6.0.0-beta.1-windows-x64-setup.zip` |
| Linux setup | `FRELLED-6.0.0-beta.1-linux-x64-setup.zip` |
| Extension inside setup | `frelled-6.0.0-beta.1-<platform>.zip` |
| Developer bundle | `FRELLED-6.0.0-beta.1-developer.zip` |
| Release checksums | `SHA256SUMS.txt` |

Use a stable extension ID `frelled` and isolated local repository module
`frelled_local`, giving installed identity `bl_ext.frelled_local.frelled`.
These replace experimental Stage 3 identities only in the new candidates.
The display name is FRELLED. Manifest and artifact versions must agree.
Each candidate increments the prerelease sequence. Never replace different
package bytes under the same published version/name. Verify prerelease handling
with Blender 5.2.1 before treating this naming proposal as implemented.

Both user and developer packages record the full source commit, release version,
target platform, build-tool revision and dependency-lock hashes. No tag, push or
publication is authorised by this contract. A local build may record an explicit
dirty-worktree inventory for investigation, but a distributable candidate must
come from the recorded clean source revision.

## User extension inclusion list

Paths in the source column are relative to the repository. Select only tracked
files. Expand these rules into an exact file list before building. Reject missing
required files and unexpected members in the finished archive.
The [source snapshot](source-inventory.json) records 213 current inputs at
`aae3b5a`: 210 direct-copy runtime/help files, the template, wrapper and inherited
MIRIAD notice. Generated release files and dependencies are separate inputs.

| Source or generated input | Extension destination / rule |
| --- | --- |
| `FRELLED 6/viewer/*.py` | `viewer/`, all maintained runtime and worker modules |
| `FRELLED 6/viewer/catalogue_html.html` | Same relative runtime path |
| `FRELLED 6/viewer/catalogue_display.js` | Same relative runtime path |
| `FRELLED 6/frelled_animation/*.py` | `frelled_animation/`, retaining public animation entry points |
| `FRELLED 6/docs/help/**/*.md` | `docs/help/`, existing help including honest placeholders |
| `FRELLED 6/launch_profile.py` | `launch_profile.py` |
| `FRELLED 6/installed_dependencies.py` | `installed_dependencies.py` |
| Installed wrapper based on `tools/stage3h_extension/__init__.py` | Release `__init__.py`, without experimental branding |
| Generated release manifest | `blender_manifest.toml`, exact platform and wheel list |
| Generated dependency check pins | `dependency_pins.json`, including the Qt pair |
| Verified platform wheels | `wheels/`, 24 unmodified wheel files |
| Sanitised development-layout copy | `FRELLED_v6.0.0_dev.blend`, retain the current internal basename to avoid an unrelated runtime rename |
| Generated release metadata | `release.json` and package file inventory |
| GPL text, inherited notices and dependency notices | `LICENSE`, `THIRD_PARTY_NOTICES.md`, `licenses/` |
| Linux private cursor library and original notice | `native/linux-x64/` and `licenses/libxcb-cursor0/`, Linux only |

The HTML and JavaScript are runtime resources, even though several narrow Stage 3
harness builders copied only Python modules. They must be present and exercised
in the release package. This is a packaging requirement, not a runtime code fix.

Build the template from the preserved development blend using the Stage 3I
sanitisation approach. Remove embedded startup modules, development code-root
and project identity. Audit remaining text blocks, external file references,
cube/project state and personal paths. Preserve the established UI layout,
selectability and scientific defaults. Only the generated copy may be saved.

The Linux candidate carries the already tested private `libxcb-cursor.so.0`
from Ubuntu package `libxcb-cursor0` 0.1.1-4ubuntu1, with recorded archive/library
hashes and original copyright notice. Do not install the Debian package into
the OS. Restrict its lookup to the Qt child process, preferring an available
system library and using the private copy when needed. The precise release
lookup must be checked against the accepted private-library integration.
Do not advertise this one library as a complete replacement for desktop libraries.

Do not prune, rewrite or unpack/repack upstream wheels. Their plugins, data,
fonts and notices stay intact. Omit the full PySide6 metapackage and Addons.

## Setup kit inclusion and installation behaviour

The kit contains its extension ZIP, platform-appropriate `Install_FRELLED` and
`Start_FRELLED` entry points, a standard-library bootstrap, `README.txt`, short
developer-download information, licence/notices and a verified kit inventory.
These release entry points are to be implemented. The source `Start_FRELLED`
route is evidence to reuse, not an installed-package installer to copy blindly.

The bootstrap uses the selected Blender's bundled Python. It must not depend on
a user-installed Python, pip or a checkout. Blender itself remains an external
download. Honour `FRELLED_BLENDER`, validate the selected version/platform and
provide a readable failure if it is missing or incompatible. In Linux test
instructions the known executable is
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.

Select one stable installed beta profile, independent of the extracted kit path:
`FRELLED6/profiles/beta-5.2` under Windows local application data or Linux
`XDG_CONFIG_HOME` (default `~/.config`). Preserve the explicit
`FRELLED_PROFILE_DIR` override. Pass that profile explicitly, avoiding the current
source-path-derived default identity. Register `frelled_local` only inside its
isolated extension resources. Updates reuse the same profile and extension ID.

Create configuration, scripts, datafiles and extension directories before
starting Blender. Windows uses the proven extended-path extension root, CRLF
command files and quoted Unicode/space-containing paths. User science-output
paths still need ordinary path budgeting. No registry, PATH, file association,
normal preference or system-Python changes are part of installation.

Installation uses Blender's managed extension/wheel mechanism. It needs no
runtime dependency download. Explicit astronomy-service queries may still use
the network. Official-listing network permissions/offline compliance remain a
separate review, not a promise established by this GitHub beta contract.

`Start_FRELLED` resolves the installed extension from the selected profile,
then invokes its dependency preflight and launch service. It must not load the
kit's own copy of the runtime. On first use retain the working-folder chooser
and `Image Repository/`, `Work/Jobs/`, `Work/Logs/` layout. Projects may live
elsewhere. Updates and removal must preserve that folder, project assets and
the profile's explicit repository/settings choices.

## Relocation, updates and removal

The extracted setup kit may move after installation. Saved launchers point to
the installed profile and code, not the extracted kit or developer checkout.
Project reopen files already locate their target blend relative to themselves.
That does not establish portability of every asset reference after moving a
project folder. Existing storage rules still apply.

For this beta, generated installed launchers retain fixed Blender and profile
locations, as tested in Stage 3. **Transparent relocation of Blender or the
installed profile is not supported.** After such a move, the recovery route is
to select the intended Blender/profile explicitly, reinstall if required, open
the saved blend through the current start route and use the supported FRELLED
save operation to regenerate owned launchers. Keep custom launchers protected.
Test this documented recovery with a disposable project. Do not silently search
for or run another installation. No project/schema migration is implied.

Update or remove only after FRELLED and its owned workers close. A replacement
uses Blender's extension mechanism and keeps the stable identity/profile.
Retain the previous package for recovery. Removal targets extension-owned code
and managed dependencies through Blender, never a blanket profile/workspace
delete. On Windows, verify native-wheel removal after the required fresh process.

## Developer bundle and optional documentation

The developer ZIP has one enclosing folder matching its ZIP stem. It includes
the current source layout, development template, examples, source launchers,
build/check tools and retained development reports. It excludes Blender, wheels,
science inputs, local settings and newly generated jobs. Large historical source
and reference evidence may be obtained from the exact recorded Git revision.
The build must label omitted references rather than promise every historical
check is self-contained.

Explicit source groups under `FRELLED 6/` are `viewer/`, `frelled_animation/`,
the two root runtime helpers, maintained development blend, source launchers,
`examples/`, `docs/` and `tools/`. At repository root include `tools/`, `docs/`,
`Open_FRELLED.cmd`, `Open_FRELLED.sh`, `Start_FRELLED.cmd`, `Start_FRELLED.sh`,
`Installation Roadmap.md`, `.gitattributes` and `.gitignore`. Select tracked files
only, excluding backups and the user-only files listed below. Include the pinned
`FRELLED 6/work/miriad-reference/upstream/` tree as an explicit reference-source
exception to the general work-folder exclusion. It retains inherited provenance.
The builder emits the expanded member list for review before archiving.

Provide a portable generated `AGENTS.md` and the technical-writing guide it
references. The checkout currently points to Rhys's canonical guide outside
the repository. The developer build must copy that approved guide into its own
documentation and rebase only the generated instruction copy. Do not restore
the user's deleted `docs/TechGuide.md` in this checkout or publish a machine-only
guide path. Record the guide hash as an explicit build input.

The generated root developer README links to the preserved
`docs/phase6-installation/stage4a/DEVELOPING.md` entry point.
The concise [developer entry point](DEVELOPING.md) starts with the current
handoff, workflow and focused evidence links. Historical reports are read on
demand. h5py and historical comparison dependencies are optional developer
prerequisites, not additional user wheels.

The developer setup route reuses the verified wheels from the matching user kit
to prepare a separate developer profile through Blender's managed mechanism.
It then launches the editable source with that profile's dependency sites,
without activating a competing installed viewer. Provide an explicit source-root
argument and a clear start command. Validate this route before describing the
developer bundle as ready to use. No modification of stock Blender's libraries
or system Python is an acceptable substitute.

For the initial beta, the optional route is the **matching developer download
linked from the setup instructions**. Installing/starting FRELLED does not fetch
development material. The future release builder supplies the exact same-version
link and checksum. No in-application downloader or automatic agent provisioning
is required to produce the first candidates. Source-licence obligations must be
satisfied independently of whether a user chooses this convenience download.

## Explicit exclusions

All packages exclude `.git/`, untracked files, credentials, user preferences,
FITS/science inputs, durable cube images, saved user projects, cache trees,
bytecode, environments, downloaded Blender/wheels caches and `.blend1` backups.
Exclude Rhys's `Roadmap.md`, `Notes.txt` and machine-specific personal material.
Do not collect the parent `User Stuff/` directory.

**23 November limited-beta amendment:** future user packages must include the
supplied `M33.fits` example, as in earlier FRELLED versions. It is the sole
explicit exception to the FITS-input exclusion. Add it during the next authorised
build, after approval of the [pre-beta refinements](../beta-refinements/README.md).
No extension rebuild is authorised by this amendment alone. Select and verify
the exact sample file without collecting neighbouring user data.

User packages additionally exclude development tools/reports, raw regression
evidence, `inventory/`, `feasibility/`, legacy source trees and the development
work directory. Necessary inherited notices are deliberate exceptions, copied
to release notice locations. No release licence assertion covers excluded or
third-party material by accident.

## Build and verification plan

1. Select the recorded source commit and approved package contract. Expand exact
   file lists and platform dependency locks. Reuse Stage 3C/D hashes. Reject
   wrong tags, unmatched Qt versions, missing resources and unreviewed additions.
2. Stage files outside Git under a fresh short job in `Beta Release Testing/`.
   Check full expected output-path lengths before Windows execution. Generate
   the sanitised template and manifests without editing retained inputs.
3. Assemble notices and the corresponding-source delivery route for every
   component that requires one. Record origins and hashes. Missing rights,
   source delivery or notices prevent external distribution, not an unrelated
   repeat of the scientific suite.
4. Build/validate the extension with pinned Blender's CLI. Verify archive member
   names, safe extraction paths, hashes, exact platform wheels and required
   HTML/JS/help. Assemble setup and developer ZIPs with correct enclosing folders.
5. Record source commit, build recipe/runtime version, dependency/input hashes,
   generated-template hash and package hashes. Sort archive members and fix
   controllable timestamps/permissions. Require identical selected file contents
   for identical inputs. Report any Blender-generated binary variability rather
   than asserting byte-identical ZIP reproducibility without evidence.
6. Execute the compact package exercise below on the final artifact, with no
   developer checkout or previous stage bundles available to the installed code.
   Record version, platform, checks and logs. A source-only pass is insufficient.

| Package check | Required evidence |
| --- | --- |
| Fresh isolated install/start/restart | Correct module, managed dependencies, first-run workspace and retained settings |
| Tiny installed scientific workflow | FITS load, independently checked map, real spectrum/Qt export, supported save and reopen |
| Runtime resources | Catalogue HTML/JS generation and representative existing help resolve from installed paths |
| Owned workers | Small cancellation/closure check and two-frame animation, reusing Stage 3 fixtures |
| Update/remove/reinstall | Stable identity, project/profile/workspace preservation, no owned workers left |
| Controlled bad dependency | Readable refusal, no project opened, restoration and successful reopen |
| Relocation contract | Kit move succeeds, explicit Blender/profile relocation recovery is exercised |
| Developer extraction | Entry-point links, portable instructions, source/provenance inventory and named prerequisites |

Do not repeat all Stage 3 fault permutations or the full science regression suite
just to package unchanged code. Expand checks when changed assumptions or a new
failure justify them. In later Python-only releases reuse the builder and compact
exercise, adding feature checks for the changes. Blender/Python, native-library,
platform, storage or startup changes need broader relevant testing.

## Stage 4A checks actually performed

Verified all 213 selected source paths, sizes and SHA-256 hashes. Compared both
24-wheel candidate selections against their retained Stage 3C/D records,
including the matched Qt versions. Checked 79 local documentation links across
the new documents and affected handoffs/plan, and checked patch whitespace.
Reviewed current official licence, Qt maintenance, wheel metadata and manylinux
sources. This is source/document verification, not an executed package build,
GUI check or installation test. No runtime, blend, dependency environment or
historical evidence was modified.

## Next bounded assignment

**Stage 4B: implement the recorded Windows/Linux candidate builder and isolated
setup route**, including notices/source-delivery inventory and the compact
Windows exercise. Prepare one self-contained Mint handoff from the finished
artifact. No new Mint run, broad beta rollout, RTD setup, Mac port or publication
is required to accept this Stage 4A design. The final Qt/platform policy remains
an evidence-based limited-beta decision.
