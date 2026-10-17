# M4 AGES comparison examples

Both batches have already been run. Each `Mbspect` directory contains products
for M33TestOne and VirgoGalaxyTestOne/Two/Three/Four, with the `_001` suffixes.

- [Quick files](quick/Mbspect): `<name>_mbspect.txt` inputs only, plus input provenance.
- [Full files](full/Mbspect): the same inputs plus `<name>_logspec.txt` containing
  inputs, measurements and the residual spectrum. Detailed diagnostics are in
  `<name>_provenance.json`, outside the AGES text contract.
- [Saved request](request.json) uses the original six examples' settings, including
  their historical `device=/XSERVE` request. No plotting was performed (M5).
- [Quick terminal](quick-terminal.txt) and [Full terminal](full-terminal.txt) include
  the intentionally rejected M33TestTwo fit. Neither batch writes AGES products
  for that failed analysis. `partial_failure` and exit code 1 are expected.

Suggested first comparison:
[Virgo Point Full](full/Mbspect/VirgoGalaxyTestOne_001_logspec.txt),
[Virgo Point Quick](quick/Mbspect/VirgoGalaxyTestOne_001_mbspect.txt).
The Sum examples are TestTwo/TestThree. Average with Hanning smoothing is TestFour.
M33TestOne demonstrates unavailable width warnings without invented width values.

`in=` and `#File:` name the actual FITS input, rather than the old `.mir` alias.
To feed the input file back into real MIRIAD, substitute your MIRIAD dataset for
`in=`. Whitespace, key order, tagged measurements and column precision follow the
original logs. Two historical anomalies are intentionally not reproduced:
`#BPA=0.0` is replaced by `#      Width minimiser:` (Rhys's 7 October guidance),
and TestTwo's stale spectrum comment naming TestOne uses its actual input comment.
Please check these differences with the real AGES parser/upload workflow.

From the outer project directory, rerun both modes into a new directory:

```powershell
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' `
  'FRELLED 6/tools/prepare_ages_examples.py' `
  --output 'FRELLED 6/work/ages-products/my-comparison'
```

Or rerun one mode using the saved batch request:

```powershell
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' `
  'FRELLED 6/viewer/spectrum_worker.py' `
  --request 'FRELLED 6/work/ages-products/examples/request.json' `
  --output 'FRELLED 6/work/ages-products/my-full-run' --save-mode full
```

For one region use a request object without `regions`, plus `--name Object_001`.
All output directories must be new. Existing products are never overwritten.
The native GUI and graphical preview remain M5/M6 work.

[Format contract and validation](../../../docs/SPECTRAL_AGES.md).
