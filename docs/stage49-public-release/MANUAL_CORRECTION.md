# Same-release manual correction — 1 December 2026

Rhys corrected malformed Markdown links and image/header spacing, and removed the
three superseded OS-specific installation pages. He requests replacement of the
online and packaged manuals within the existing release, plus a directly readable
online changelog. No new release, version or release tag is created.

## Scope and provenance

Documentation checkpoint: **c47b010**. Application source remains **dd4796e**,
the commit referenced by `v6.0.0-beta.20261201.2`. The extension `release.json`
and developer inventory record the separate `documentation_revision`. The
replacement release notes explain this distinction and link to that commit.
The release tag is not moved.

`tools/refresh_release_docs.py` prepares replacements under
`../Beta Release Testing/R49/m1/`. It replaces HTML inside both extension ZIPs,
refreshes Markdown/assets and HTML in the developer ZIP, and creates the matching
standalone manual ZIP. It regenerates every affected inventory and checksum.
The original archives remain in their previous folders. M33 and the original
changelog are unchanged.

The site now includes `changelog.html`, generated from the existing changelog
with escaped text and wrapped lines, plus a plain-text copy. README, manual and
release notes link to that readable page rather than the release attachment.
The six ordinary release downloads remain available, plus their checksum list.

## Verification

The export passes with **53 content pages, 268 checked HTML references, 88 unchanged
source files and zero warnings**. "Gotchas" and "Manual method" were checked as
real rendered headings. The three removed guides are absent from the source
snapshot, HTML and replacement archives. [Export receipt](evidence/manual-correction/export.json).

All replacement ZIP paths, member hashes, CRCs and exact inventories were checked.
The extension manifests are identical to the originals. All **308 Windows** and
**309 Linux non-documentation members** remain byte-for-byte identical, including
application code, wheels and the layout. The developer bundle retains **3,267
non-documentation members** unchanged. Only documentation and its inventories/
provenance metadata are replaced. No native Blender or scientific regression was
rerun for this data-only replacement.
[Archive audit](evidence/manual-correction/refresh-audit.json).

The replacement Windows/Linux ZIPs are **176.6/207.0 MB**, the developer ZIP is
**293.5 MB**, and the standalone manual ZIP is **22.6 MB** (decimal sizes).
The hosted tree contains 56 manual deliverables, the HTML/plain-text changelog
and a hosting-only `.nojekyll` marker.
[Publication record](evidence/manual-correction/publication.json),
[new checksums](evidence/manual-correction/SHA256SUMS.txt).

## Published replacement

The four documentation-bearing ZIPs and `SHA256SUMS.txt` were replaced in the
existing [beta release](https://github.com/RhysyT/FRELLED_6_Beta/releases/tag/v6.0.0-beta.20261201.2).
M33 and the downloadable changelog retain their original release assets/hashes.
The release notes now identify the separate documentation checkpoint. No release
or version was added, and the original tag remains unchanged.

The [online manual](https://rhysyt.github.io/FRELLED_6_Beta/) and
[readable changelog](https://rhysyt.github.io/FRELLED_6_Beta/changelog.html) are live.
Pages commit `2d06972df102fe823d1e3f6bccfb7f5685f0c1b3` is a normal child of the
previous Pages commit. [Hosting receipt](evidence/manual-correction/manual-commit.json).

**16 live checks pass**, covering the existing public beta, seven-asset selection,
all server-reported asset sizes/SHA-256 digests, successful download responses,
both upstream source archives, exact bytes for all 58 hosted files, an HTML
changelog response without a forced-download header, 404 responses for all three
deleted installation pages and preservation of the original M33 fixture.
[Live verification](evidence/manual-correction/online-verification.json).

Existing installed copies retain their previous offline manual until their
installed extension files are refreshed. Online readers receive the corrected
manual directly. Application behaviour is unchanged.
