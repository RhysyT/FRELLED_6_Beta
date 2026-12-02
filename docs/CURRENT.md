# Current handoff — local Help refinement, 2026-12-02

## Scope and next action

Rhys has sent the release to the limited beta group and awaits feedback. Local
source startup now adds the FRELLED Help entries through `viewer/help_menu.py`.
It and the local extension entry use the requested tooltips and put "Open FRELLED
interface" last. Source opening retains unsaved-work confirmation. Twenty focused
native checks pass, and the menu/dialog screenshots were inspected.
[Local report](local-help-menu/README.md). These changes are local only, with no
ZIP rebuild, release update or push. **Next: Rhys's next feature assignment in a
new conversation.** A source-viewer restart imports the new menu module.

**The public beta release is published:**
[v6.0.0-beta.20261201.2](https://github.com/RhysyT/FRELLED_6_Beta/releases/tag/v6.0.0-beta.20261201.2).
Its annotated tag retains the original application source checkpoint
`dd4796e0be38a430c8e385d4ade7bf21924dc6d9`. The development branch was pushed.
The [online manual](https://rhysyt.github.io/FRELLED_6_Beta/) is live through
GitHub Pages. [Release report](stage49-public-release/README.md).

The existing release's manuals were subsequently corrected at documentation
checkpoint `c47b010`, without changing application code, version or tag.
[Correction and live checks](stage49-public-release/MANUAL_CORRECTION.md).

Rhys accepts the first user-feedback round and confirms that the preceding
Linux direct-install ZIP works exactly as intended on Gallifrey. This release
includes those corrections, his updated manual and matching Windows/Linux builds.
Collect public beta feedback. Read the Docs, broader platform coverage
and future feature development remain separate assignments. Rhys has removed the
superseded OS-specific installation pages.

Development remains on `phase3-project-assets`. Phase 5 is accepted at
`phase-5-complete`. Main retains Phase 2. The public
[beta repository](https://github.com/RhysyT/FRELLED_6_Beta) is the sole origin.
The archived private backup must receive no pushes. [Git scope](LOCAL_GIT.md).

## Release files, manual and Help

Original build: `../Beta Release Testing/B4/r49/`. Current replacement assets:
`../Beta Release Testing/R49/m1/`. Windows and Linux direct-install ZIPs are
176.6 MB and 207.0 MB respectively. The release also supplies the matching developer
ZIP, standalone offline-manual ZIP, optional `M33.fits`, `Changelog.txt` and
`SHA256SUMS.txt`. Older setup kits and the complete third-party-source companion
remain local. No dependency download or established-installation change was needed.

Both extensions contain the same exported HTML manual. `extension_entry.py` adds
"FRELLED manual" to Blender's Help menu, opening the installed copy through a file
URI and falling back to the public manual URL when absent. Its separate "Report
a FRELLED issue" entry links to this repository's issues. Standard Blender Help
entries remain available. The README and illustrated guide use real, versioned
release-asset URLs. M33 remains outside the extension and Git, with download links
that work from both online and offline manuals.

The corrected manual contains 53 content pages and 268 checked HTML references,
with zero export warnings and 88 unchanged audited source files. Its 56 deliverable
files are hosted on `gh-pages`, alongside readable HTML/plain-text changelog copies
and a hosting-only `.nojekyll` marker. The manual files match the packaged HTML.
The [changelog](https://rhysyt.github.io/FRELLED_6_Beta/changelog.html) opens directly
in a browser. No Read the Docs or
automatic release-building workflow was introduced.

The canonical changelog is `../User Stuff/Notes/Changelog.txt`. The builder's
`--changelog` input copies it verbatim into both extensions, the developer bundle
and the separately published download. The original remains in place for Rhys.
The existing licensing policy supplies exact Qt and PySide/shiboken 6.9.3 upstream
source links beside binary downloads, with verified internal archives retained
as fallback. The developer source download remains a separate release asset.

## Checks actually run

The original release archives pass 36 Windows and 38 Linux delivery assertions,
including offline-manual/changelog hashes, locked wheels, platform/source identity,
exact inventories, CRCs, source companions and the script-free empty layout.
All 391 protected files and normal Blender configuration inventories match.
The longest anticipated source/developer path is 233 characters.

The original Windows package passes 71 native installation, science, reopen and
lifecycle assertions. All 390 native-test protected files match. The release
report retains the Help screenshot and detailed scope. No task-owned Blender
process remains.

Nine initial pre-publication checks verified all seven uploaded asset sizes/hashes.
The documentation refresh verifies exact ZIP inventories/CRCs and preserves all
308 Windows and 309 Linux non-documentation members byte-for-byte, including
code, wheels and layout. The developer bundle retains 3,267 such members.
No Blender/scientific tests were repeated for that documentation-only replacement.

Sixteen current live checks verify the existing beta and asset selection, all
GitHub SHA-256 digests, every download response, both upstream source URLs, all
58 hosted files, readable changelog response headers, removal of the three old
installation pages and preservation of M33. Evidence is retained in the correction
report. No new native Linux run or full scientific regression was
performed for the manual/Help addition. The preceding Linux route has Rhys's
native confirmation, retained in [its report](stage48-linux-direct-install/README.md).

## Accepted feedback and runtime behaviour

[The query report](stage47-query-feedback/README.md) retains 46 native and 131
focused existing assertions. The independent SDSS query-release selector offers
DR12–DR19, defaulting to DR19. Direct image retrieval retains its existing choices.
Legacy chart links use the actual image page. Basic marker queries retain usable
NED/SIMBAD results during partial outages, warn briefly and preserve existing
markers if neither service succeeds anywhere. Enabling "Objects" also enables
"Redshifts", which remains editable. Detailed failures go to console/worker logs.

[The spectral report](stage46-spectral-feedback/README.md) retains 262 focused
assertions and visual evidence. Spectra have an independent FITS chooser, with
one-way synchronisation from Display/Analysis. Display regions transfer through
world coordinates into that cube, including ranges, masks and extraction positions.
Other panels become available after extraction while the plot remains open.
Unselected Whole Cube regions no longer mask targets. One spectral job/preview
and the existing save/folder/output-name guards remain supported.

Direct installation asks for a working folder once, retaining it across ordinary
restarts, disabling/re-enabling and updates. Native uninstall removes per-extension
settings while retaining external projects. Saved projects reopen through Blender
with the extension enabled. Source and isolated launchers retain their own routes.
`Open_FRELLED.cmd` still runs this source checkout without building a ZIP.

Eevee remains the default and Direct GPU optional. Gallifrey feedback confirms
practical gains. Transparent ordering, cursor occlusion, mesh artifacts and exact
mixed-colour parity remain accepted limits. Figures/animations use Eevee and
restore state. [Renderer evidence](stage39-direct-gpu/RESULT_39C.md).
Preserve selectable objects/outlines and the accepted scientific/storage behaviour.
[Storage](phase5-developer-tools/stage27/README.md) retains immutable shared images,
packed reopen and confirmed relocation/deletion. Use `work_paths` for disposable
outputs. Supplied FITS, durable image repositories and project assets remain protected.
