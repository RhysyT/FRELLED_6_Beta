# Beta publication — 9 December 2026

Rhys authorised publication of the validated patched assets and updated manual.
[FRELLED 6.0.0-beta.20261209.1](https://github.com/RhysyT/FRELLED_6_Beta/releases/tag/v6.0.0-beta.20261209.1)
is public and marked as a prerelease. Publication time was 10:58:05 UTC
(11:58:05 Budapest). The [online manual](https://rhysyt.github.io/FRELLED_6_Beta/)
was updated from the validated `R49/p70/site` tree.

The annotated tag `v6.0.0-beta.20261209.1` resolves to the exact packaged source
checkpoint `85e1b2c7f52893b13a661143fe20b44971543efe`. Its tag object is
`7ca858af5b7accc925f6091bffef4de38a386bde`. The development branch was pushed
at `73c9f09437a5a49f352d09bf5fefb763a28a13b6` before release creation.
This publication record follows in a separate documentation commit.
Historical `main` was neither merged nor pushed. The sole destination was
`RhysyT/FRELLED_6_Beta`.

## Published selection and verification

The existing `R49/p70/publication.json` selected the Windows and Linux extension
ZIPs, matching developer ZIP, standalone manual ZIP, M33 example and changelog.
`SHA256SUMS.txt` is the seventh download. Setup kits and the complete third-party
source companion remain local under the existing delivery policy. No archive
was rebuilt or altered.

- [Preflight](preflight.json): all six asset sizes and SHA-256 hashes, checksum
  contents and all 59 manual-tree files matched the manifest before upload.
- [Draft verification](draft-verification.json): nine checks passed, covering
  prerelease state, the exact asset selection and all seven GitHub sizes/digests.
  The draft was then published with the prepared release notes unchanged.
- [Manual publication](manual-commit.json): all 59 files were committed to
  `gh-pages` at `cd30569e92742445b3c34247b3ef6609585c835a`. GitHub Pages reported
  that exact commit built successfully, with no error.
- [Online verification](online-verification.json): 15 checks passed, including
  all public download links, upstream corresponding-source links, byte identity
  of all 58 served manual files, HTML changelog delivery and preservation of the
  original M33 fixture. `.nojekyll` is the remaining tree file.
- [Live downloads](live-downloads.json): all seven public assets were streamed
  and independently hashed after publication. All 766,938,901 bytes matched the
  expected sizes and SHA-256 hashes. The release-note body matched the prepared
  text, and the remote annotated tag resolved to the packaged checkpoint.

## Preservation and limits

The unrelated `AGENTS.md` and `Roadmap.md` edits, deleted `docs/TechGuide.md` and
untracked manual `index.md.backup` were excluded from publication commits.
Their initial hashes or absence are retained in the preflight record and checked
again at completion. The final changelog remained unchanged.

No feature work, full rebuild, installation, Blender execution or new scientific
regression was performed. The accepted Gallifrey results and shutdown-guard
validation remain in the [patch report](../patch/README.md) and its linked
evidence. The tag intentionally predates the later audit/publication reports.
