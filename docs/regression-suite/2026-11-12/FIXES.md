# Regression fixes — small batches

Rhys authorised investigation and corrections in small batches after the
[full regression run](README.md). No user input is currently needed.

## Batch 1 — particle snapshot converter

The converter loaded `particle_io.py` under an unrelated standalone module name.
The reader now imports the package-relative `safety_policy`, so conversion failed
before checking any generated FITS table. This was a converter bug, not an
outdated scientific expectation.

`tools/convert_gadget_particle_snapshot.py` now imports the authoritative reader
through a private package namespace pointing at the viewer source directory.
Relative imports work without executing Blender-dependent `viewer/__init__.py`.
An existing Blender `viewer` package is preserved. Conversion, sampling, scientific
values and output checks remain unchanged.

The maintained `particle_images` check now also invokes the actual converter CLI
with the ordinary bundled scientific Python, checks the requested sample count
and verifies that conversion preserves the active Blender viewer package.

Validation: **30 assertions passed**, including complete/sample conversion,
standalone CLI, all 5,633,920 finite M33 voxels, appearance mappings, save/reopen,
native point-cloud count and SPH image-data reuse. The 846,080 non-finite/blank
voxels were reported separately. No viewport pixel claim is inferred from these
background checks. The inventory audit and Git whitespace check also passed.

Evidence: [runner result](batch01-results.json),
[assertion report](batch01-particle-images-checks.json).
Disposable outputs remain in
`%TEMP%/FRELLED-regression-fixes-20261112/Runs/518b027ff9ad/`.

This resolves one previously failing entry. Combining this focused result with
the preceding recorded outcomes gives **163 passed, 10 failed, none blocked**.
The complete profile has not been repeated after this fix. Next batch: investigate
SPH failed-load state before the separate GPU-depth issue. Remaining failures
are listed in the original report.
