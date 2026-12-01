# Public beta release preparation — 1 December 2026

**Documentation correction:** the [same-release manual refresh](MANUAL_CORRECTION.md)
supersedes the original manual and archive hashes below, retaining the application
version and tag. This report's initial build/native results remain historical.

Rhys accepts Linux direct installation and requests a tagged GitHub release after
resolving manual hosting, download links, optional M33 delivery and Blender Help
integration. The candidate version is **6.0.0-beta.20261201.2**.

The repository README provides versioned Windows/Linux extension links, the online
manual, optional M33 download, matching developer ZIP, standalone manual ZIP and
exact upstream Qt and PySide/shiboken 6.9.3 source links. Verified third-party
archives remain cached as a fallback under the existing source-delivery policy.
The full source companion ZIP is still built but is not a required new public
upload for each FRELLED version.

Both extensions include the same exported HTML manual. The extension's addition
to Blender's Help menu opens that installed copy, falling back to the public manual
URL when no local copy exists. Its separate "Report a FRELLED issue" entry links
to this repository's issues. Standard Blender Help entries remain available.

M33 is a separate release asset. Absolute versioned links from the manual work
online and offline, with a connection needed only to download the FITS file. A
relative FITS link beneath the manual source would cause the exporter to copy it
into the offline extension, so the existing FITS fixture is retained outside Git.

Rhys's new installation guide and screenshots are included. Old Windows/Linux
guides now point to it, and the macOS page states that no extension is available
in this beta. Rhys accepts this temporary treatment and will archive those pages
himself for a future release. One malformed link to the Main data controls panel
in the performance guide was corrected while preparing the export.

`tools/prepare_public_release.py` prepares the selected public assets, a checksum
list, release notes and a static manual tree. It does not publish. The maintained
builder constructs and validates both extensions from a recorded Git checkpoint,
using existing verified dependency caches. Tests and final publication results
will be recorded here after they complete.

The maintained `../User Stuff/Notes/Changelog.txt` is an explicit build input.
It is copied verbatim into both extensions, the developer bundle and a separate
public `Changelog.txt` download linked from the README and release notes. The
original remains authoritative and is not edited by packaging.

## Built candidate and checks

Source checkpoint: **dd4796e0be38a430c8e385d4ade7bf21924dc6d9**.
Build: `../Beta Release Testing/B4/r49/`.
Public assets and static manual: `../Beta Release Testing/R49/pub/`.

| Public asset | Decimal MB |
| --- | ---: |
| Windows direct-install extension | 178.3 |
| Linux direct-install extension | 208.7 |
| Developer source bundle | 295.7 |
| Standalone offline manual | 24.9 |
| M33 and changelog | Separate optional downloads |

The maintained manual exporter passes with **56 content pages, 269 checked HTML
references, 91 unchanged source files and zero warnings**. The deliverable tree
contains 59 files, plus a hosting-only `.nojekyll` marker. The online and packaged
copies are prepared from the same hashes. [Export receipt](evidence/manual-export.json).

The exact final ZIPs pass **36 Windows and 38 Linux delivery checks**, including
all manual/changelog hashes, locked wheels, platform/source identity, exact
inventories, CRCs, source companions and script-free layout. All **391 protected
files** and normal Blender configuration inventories remain unchanged.
[Windows audit](evidence/windows-delivery.json), [Linux audit](evidence/linux-delivery.json).

The Windows extension passes **71 native assertions**: 39 installation/Help/science
checks, eight reopen checks and 24 lifecycle checks. These include the installed
offline-manual URI, online fallback, exact FRELLED issue URL, separate Help groups,
real FITS loading, an independently checked peak map, project save/reopen, two
animation frames and repeated disable/enable. All **390 native-test protected
files** match. The [Help-menu screenshot](evidence/help-menu.png) was visually
inspected and shows both FRELLED links and the standard Blender entries.
[Native receipt](evidence/windows-native.json).

No additional native Linux run or full scientific regression was performed.
Rhys's preceding direct-install Linux confirmation is retained in the previous
report. This candidate adds the manual and Help link to the same runtime.

[Build receipt](evidence/build.json), [selected public checksums](evidence/SHA256SUMS.txt),
[publication plan](evidence/publication.json), [release text](evidence/release-notes.md).
The older setup ZIPs and complete third-party-source companion remain local.

## Publication

Published as the tagged prerelease
[v6.0.0-beta.20261201.2](https://github.com/RhysyT/FRELLED_6_Beta/releases/tag/v6.0.0-beta.20261201.2).
The annotated tag resolves to the exact packaged source checkpoint, `dd4796e`.
The current development branch was pushed without merging the historical `main`.

The [online manual](https://rhysyt.github.io/FRELLED_6_Beta/) is served directly
through GitHub Pages from the dedicated `gh-pages` branch. Its source commit is
`2b67054782b2685cb904dacf5971bb329c7329d6`, containing only the 59 deliverable files
and `.nojekyll`. It uses the same relative page links and embedded images as the
offline copy. No Read the Docs setup or automatic release-building workflow was
introduced. [Manual publication receipt](evidence/manual-commit.json).

Before publishing, **nine preflight checks** verified the draft's expected tag,
prerelease status, seven-asset selection and every server-reported asset size and
SHA-256 against the prepared files. [Upload receipt](evidence/draft-verification.json).

After publishing, **14 live checks pass**: the public beta tag and exact asset
selection, all seven GitHub asset sizes/digests, both upstream source-download
URLs, successful HTTP responses for every asset, exact hosted contents for all
59 manual files and preservation of the original M33 fixture.
[Live verification](evidence/online-verification.json).

The release contains the two direct-install extensions, developer ZIP, standalone
manual ZIP, `M33.fits`, `Changelog.txt` and `SHA256SUMS.txt`. README and manual
download links use `/releases/download/v6.0.0-beta.20261201.2/<filename>`, rather
than placeholders or the GitHub "latest" route, which would be unsuitable for
these prereleases.

For future releases, the versioned download links need the new tag and filenames.
The manual is exported before building. `--html-manual` and `--changelog` select
the exact deliverable inputs. `prepare_public_release.py` prepares the public
asset selection, and `publish_manual.py --push` publishes the verified HTML tree
without changing the active checkout. It preserves any preceding Pages commit
as its parent and uses a normal fast-forward push. `check_public_release.py`
supports draft hash verification and the final public URL/content check.
