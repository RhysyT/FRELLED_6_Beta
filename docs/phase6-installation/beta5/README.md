# Linux beta.5 rebuild — 27 November 2026

**6.0.0-beta.5** was built locally for Rhys's Gallifrey test and subsequent beta
distribution, from source **`ebf8836e44f31ed7ec48e449a712d6af5b648ed7`**.
Only the Linux target was built. No upload, push, installation, dependency update
or native Linux execution was performed. Existing beta.4 artifacts are retained.

## Artifacts

The distribution files are in `../Beta Release Testing/B4/n27/packages/`:

| File | Size (decimal MB) |
| --- | ---: |
| `FRELLED-6.0.0-beta.5-linux-x64-setup.zip` | 280.0 |
| `FRELLED-6.0.0-beta.5-developer.zip` | 299.6 |
| `FRELLED-6.0.0-beta.5-third-party-sources.zip` | 1,119.5 |

The setup ZIP contains the actual extension ZIP, Install/Start/Remove scripts,
the HTML manual and M33 example. The standalone extension is also retained at
`../Beta Release Testing/B4/n27/built-linux-x64/frelled-6.0.0-beta.5.zip`
(229,468,319 bytes). The source companions retain the established release licence
and redistribution scope. [Checksums](evidence/SHA256SUMS.txt).

## Source and manual inputs

The source checkpoint includes Rhys's current user-facing guide/help/manual edits,
new manual screenshots, the performance page and removal of the old single-file
HTML export. Their wording was preserved. His manual backup, Roadmap, AGENTS edits
and separate TechGuide deletion remain outside this checkpoint.

The accepted export was copied directly from
`FRELLED 6/docs/HTML_manual/`, after Rhys replaced a placeholder link, reran the
exporter and confirmed the result. Its report records **54 pages, 259 checked HTML
references, 86 unchanged audited source files and zero warnings**. The 57 indexed
deliverable files match exactly in the setup, inner extension and developer bundle.
The local `_meta` diagnostics are excluded. There is one root entry file inside
each packaged `HTML_Manual/`, opening its manual index.

The only supplied FITS input is the same approved `M33.fits`, copied without
modification. Its bytes and all manual input hashes are recorded in
[the build receipt](evidence/build.json) and [delivery verification](evidence/delivery.json).

## Remaining manifest gate corrected

During rebuilding, the manifest generator was found still declaring a minimum of
5.2.1 and an exclusive maximum of 5.3.0. That would undermine Rhys's earlier
instruction to warn and allow experiments with other Blender/Python versions.
The maximum was removed and the manifest now uses the extension-system floor,
**4.2.0**, documented by Blender's [manifest schema](https://developer.blender.org/docs/features/extensions/schema/1.0.0/).
The archive checker asserts this policy on the actual built manifest.

This permits an installation attempt; it does not establish compatibility with
older/newer APIs or Python binary wheels. Blender **5.2.1 / Python 3.13.13** remains
the tested baseline. The setup's warning/continuation choice and actual dependency
errors remain in force. Rhys was informed before the build. No other runtime
changes were made for packaging.

## Verification and isolation

The maintained builder ran in Windows using the established external Blender
5.2.1 and existing hash-verified source/wheel/native-library caches. No downloads
or dependency installations were needed. The Linux extension build and Blender
extension validation commands passed. The generated layout has one scene, zero
objects, no startup texts and no external references.

**40 delivery checks pass**, covering archive hashes/CRCs and safe member paths,
exact inventories, actual setup extraction and extracted hashes, source/version/
platform identities, the 24 locked Linux wheels, all authoritative runtime/help
resources, the manual and M33 copies, the manifest gate, script line endings,
developer inventory, matching source artifacts and checksum list.

The before/after preservation comparison found all **365 protected files
unchanged**, including normal Blender configuration, installed library metadata/
records, documentation, manual output, source template, writing guide and M33.
Build resources were separate existing directories under `B4/n27/build-profile`.
Verification resources/output are under `B5v/n27`, using `work_paths`.
The longest checked developer path was **224 characters**, with extracted setup
paths also checked below 240. No system settings, normal preferences or supplied
scientific data were changed.

Retained build and verification outputs total about **4.41 GB**. No cleanup was
performed. Recent feature-specific checks retain their earlier scope; the full
functional regression suite was not repeated for this packaging run.

## Native test handoff

Rhys has [confirmed the listed revisions on Gallifrey](NATIVE_RESULT_2026-11-27.md)
and limited basic operation with Blender 5.3.0. No full 5.3 test suite was run.
From the unpacked setup folder, the existing commands are:

```sh
FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Install_FRELLED.sh
FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Start_FRELLED.sh
```

This setup includes the cumulative post-beta.4 fixes, the version warning and
success-message scripts, central-image declaration refinement and latest manual.
NED's previously diagnosed remote asynchronous queue behaviour remains external
to this package. Native practical acceptance is recorded in the linked report;
beta-tester feedback and broader Blender 5.3 coverage remain separate.
