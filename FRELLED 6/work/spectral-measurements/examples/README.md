# M3 measurement and position-fit examples

Each directory contains its request and an already-run `result` directory:

- `01_VirgoGalaxyTestOne`: accepted Point fit and measured spectrum.
- `02_VirgoGalaxyTestThree`: accepted Sum fit and measured spectrum.
- `03_M33TestTwo`: intentionally rejected pathological fit. Its result contains
  failure diagnostics and no spectrum.

After Rhys's failure-reporting follow-up, the worker also prints attempted fit
parameters and diagnostic measurements at the original coordinates for the
legacy large-position-error warning. Hard solver failures remain warning-only.
The new [M33 terminal report](03_M33TestTwo/terminal-diagnostics-result/failure-diagnostics.txt)
shows this output. Its status remains failed and no spectrum is saved. Successful
runs now also print measurements and sexagesimal fitted coordinates.

Read `result/measurements.json` for extrema, moments, widths, S/N and position-fit
parameters/errors. `spectrum.txt` retains the three-column residual spectrum.
`metadata.json` contains provenance and all measurements. `diagnostics.npz`
includes the profile-derived position map. These are not AGES logs.

From the project root, rerun the Point example into a **new** directory:

```powershell
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' `
  'FRELLED 6/viewer/spectrum_worker.py' `
  --request 'FRELLED 6/work/spectral-measurements/examples/01_VirgoGalaxyTestOne/request.json' `
  --output 'FRELLED 6/work/spectral-measurements/my-point-run'
```

For a batch which rejects M33 first and then processes both Virgo regions:

```powershell
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' `
  'FRELLED 6/viewer/spectrum_worker.py' `
  --request 'FRELLED 6/work/spectral-measurements/examples/batch-request.json' `
  --output 'FRELLED 6/work/spectral-measurements/my-batch-run'
```

This batch intentionally returns exit code 1 and `partial_failure`, while its
second and third numbered region directories should contain completed outputs.
The already-run `batch-result` directory demonstrates this sequence.
Source paths resolve relative to the request file. Reference FITS/log files are
read only. No MIRIAD or Blender execution is required.

[Implementation and validation](../../../docs/SPECTRAL_MEASUREMENTS.md).
