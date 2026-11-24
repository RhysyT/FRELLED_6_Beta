# Windows and Linux limited-beta packages with HTML manual

23 November 2026. **6.0.0-beta.4** was built locally from source
**`1266014361dc78e9e199be370fc63ce8339887c7`** for Rhys's Linux help-window test
and subsequent distribution to three beta testers. No push, upload or email was
performed. Rhys will handle distribution after his native Linux test.

## Delivery

All artifacts are in `../Beta Release Testing/B4/n23/packages/`:

| Artifact | Size (decimal MB) |
| --- | --- |
| `FRELLED-6.0.0-beta.4-windows-x64-setup.zip` | 217.2 |
| `FRELLED-6.0.0-beta.4-linux-x64-setup.zip` | 247.7 |
| `FRELLED-6.0.0-beta.4-developer.zip` | 265.9 |
| `FRELLED-6.0.0-beta.4-third-party-sources.zip` | 1,119.5 |

The setup ZIPs contain the actual extension ZIP and the established
Install/Start/Remove entry points. The outer setup ZIP is not the Blender
extension. The developer and third-party source companions remain beside them
for distribution under the existing licence policy. [SHA-256 checksums](evidence/SHA256SUMS.txt).

Each setup folder, inner extension and developer bundle includes:

- `HTML_Manual/index.html`, opening the complete accepted offline manual.
- `Examples/M33.fits`, the explicitly approved example cube.

The manual is copied directly from Rhys's latest accepted export,
`../User Stuff/Testing/Jobs/manual-html/d0e27bc6b4c148dd89362aeb44605b3e/site/`.
It contains 53 content pages, a root entry page and two downloadable example
scripts. Every included file matches that export byte for byte. Its local
`.frelled-html-export.json` diagnostics are excluded. The export's accepted
zero-warning link validation remains recorded in the [manual report](../../manual-export/README.md).

The sole FITS input is the supplied `../User Stuff/FITS Files/M33.fits`,
25,922,880 bytes, SHA-256
`8ad5b9321fa310502d68b70d7d48055100c18da5174cfa47cc632a6bfc4d817f`.
It was copied into release products, not Git. No adjacent user files were collected.

## Builder and verification

`tools/build_release.py` now accepts explicit `--html-manual` and `--sample-fits`
inputs, records their hashes and verifies each copy. It retains Git-based source
export, existing dependency pins, notices, sources, launchers and isolated Blender
resource directories. Rhys's manual Markdown, images and prior single-page HTML
export entered the local source checkpoint unchanged. His backup Markdown and
unrelated working-copy changes were left outside the checkpoint.

The build used the established Windows Blender 5.2.1 and cached, hash-verified
inputs. Linux was built first, followed by Windows. Blender's extension build and
validate commands passed for both targets. Both generated layouts have one scene,
zero objects, no embedded scripts and no external references.
[Build receipt and input hashes](evidence/build.json).

The focused input checks passed **seven checks**, covering failed or warning-bearing
exports, absent entry pages, unsafe or duplicate members, changed files during
copying and an unapproved FITS filename. [Input checks](evidence/input-checks.json).

`tools/check_release_delivery.py` passed **65 archive/content checks**:

- Artifact sizes, hashes, CRCs, checksums and safe enclosing folders.
- Exact setup/extension inventories and all indexed hashes.
- Actual setup extraction and extracted hashes for both platforms.
- Explicit platform/version/source identities and all 24 locked wheels per target.
- All authoritative viewer/animation Python, help and catalogue resources.
- Exact approved HTML and sample hashes in setup, extension and developer archives.
- Windows CRLF entry points and Linux LF/executable entry points.
- Empty script-free layout receipts and unchanged protected files.

[Delivery results](evidence/delivery.json). The before-build snapshot enumerated
**515 files**, including normal configuration/package files, documentation,
the accepted HTML export, source template and sample. All those hashes remained
unchanged. This does not repair or revalidate the normal dependency preparation
affected by the earlier regression isolation incident.

The longest selected developer path was 224 characters. Checked setup extraction
paths stayed below 240 characters. Outputs total about **5.25 GB**, comprising
4.78 GB of build products and 0.47 GB of verification copies/evidence. Rhys was
notified at the 5 GB threshold and explicitly deferred cleanup until tomorrow.
No cleanup was performed.

## Remaining validation

**24 November:** Rhys reports that both Windows and Linux installers work,
including his local fresh Windows installation. The
[support and cleanup review](CLEANUP_REVIEW_2026-11-24.md) records the intentional
baseline refusal and identifies disposable build copies. No cleanup was performed.

The packages contain the accepted [pre-beta refinements](../beta-refinements/README.md),
including the Linux/X11 help-window sizing change. During package construction,
these packages were not installed or run as installed viewers. No installation matrix,
full regression or native Linux check was repeated. The previous accepted
installation and source-test evidence retains its original scope.

Rhys's next check is to open, close and reopen two different help pages on
Gallifrey, checking that the help windows open compactly, remain manually
resizable and leave the main Blender window unchanged. The known executable is
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`. Native confirmation is pending.
