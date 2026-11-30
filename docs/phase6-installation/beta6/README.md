# Linux beta.6 — Direct GPU review build

29 November 2026. **6.0.0-beta.6** was built from source
`536599fd77ad9cb1aea1f30d1a5140333de477bc` for Rhys's Gallifrey comparison.
Only Linux x64 was built. This uses the existing packaging arrangement, with
the extension inside the setup ZIP. No publication, push or installation was
performed during building. Rhys's subsequent native Linux rendering review is
recorded below.

## Downloads on this machine

Files are under `../Beta Release Testing/B4/n29/packages/`:

| File | Size (decimal MB) |
| --- | ---: |
| `FRELLED-6.0.0-beta.6-linux-x64-setup.zip` | 280.0 |
| `FRELLED-6.0.0-beta.6-developer.zip` | 316.1 |
| `FRELLED-6.0.0-beta.6-third-party-sources.zip` | 1,119.5 |

The standalone extension is retained at
`../Beta Release Testing/B4/n29/built-linux-x64/frelled-6.0.0-beta.6.zip`
(229,482,142 bytes). The setup ZIP contains that extension plus the existing
Install/Start/Remove scripts, HTML manual and M33 example. Companion source
archives retain the existing release distribution scope.
[Checksums](evidence/SHA256SUMS.txt), [build receipt](evidence/build.json).

## Included changes and verification

This includes the accepted [Direct GPU renderer and Stage 39C clipping](../../stage39-direct-gpu/RESULT_39C.md),
opaque-object depth handling, opaque-map invalid-pixel behaviour and the one-time
wireframe switch when enabling "Region clip". Eevee remains the default.
Direct GPU is optional. Mesh artifacts, cursor coverage at high opacity,
isosurface visibility and general transparent ordering retain their accepted
limitations. Figures and animations explicitly use Eevee.

The build used the established Windows Blender 5.2.1 and existing hash-verified
Linux wheel/native-library and source caches. No downloads, dependency changes
or runtime edits were needed. The 24 Linux wheel pins and compatibility-warning
policy are unchanged. Blender extension build and manifest validation passed.

**40 delivery checks pass.** These cover archive hashes/CRCs and safe paths,
exact inventories, actual setup extraction and extracted hashes, source/version/
platform identities, the 24 locked Linux wheels, all authoritative runtime/help
files (including the new GPU modules), manual/sample hashes, shell-script
permissions/line endings, source companions and checksum list. The generated
layout has one scene, zero objects, no startup texts and no external references.
[Verification receipt](evidence/delivery.json).

All **365 protected files** were unchanged against the snapshot taken immediately
before building. This includes normal Blender configuration, installed-library
metadata, source template, documentation/manual, writing guide and M33. The
approved manual export and example were reused without edits. Personal AGENTS,
Roadmap and TechGuide working-tree changes and the manual backup remain outside
the source checkpoint. Prior beta.5 artifacts remain intact.

Separate build resources are under `B4/n29/build-profile`; verification outputs
are under `B6v/n29`, with `work_paths`. The longest anticipated developer path
was 224 characters, and setup extraction paths passed the below-240 check.
Build/verification outputs total about **4.46 GB**, retained without cleanup.
No full functional regression or native Linux run was repeated for packaging.

## Gallifrey handoff and next stage

From the extracted setup folder, the existing commands remain:

```sh
FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Install_FRELLED.sh
FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Start_FRELLED.sh
```

For this comparison, the useful observations are ordinary Eevee operation, then
Direct GPU rotation/projection changes and live region clipping/scaling at
matched appearance and pixel-size settings. M33 provides a small initial case;
Rhys can choose a representative larger cube. There is no new timing probe or
stress-test suite. Source-side Windows evidence does not establish Linux gains.

**30 November native feedback:** Rhys confirms significant Direct GPU advantages
over the Eevee lookup renderer on Gallifrey. It remains slower than TIMEWIMEY,
but is considerably more usable. This is practical rendering evidence, without
formal frame timings or a claim that all installation/analysis checks were run.

After Gallifrey feedback, Rhys plans to move to versioned GitHub Release ZIPs,
begin with a pure installation test, then resume feature development. Retaining
published ZIPs is the accepted distribution strategy. No public rebuild-from-
source workflow or ZIP-layout change is part of this build.
