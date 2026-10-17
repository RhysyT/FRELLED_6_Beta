# Miriad reference audit — M0

7 October 2026. No Miriad executable or spectral implementation was run. Reference
files were read only. [Roadmap](../../docs/MIRIAD_ROADMAP.md).

## Fixture inventory

The [machine-readable manifest](../work/miriad-reference/manifest.json) records
SHA-256 hashes, sizes, FITS header summaries, every example's input parameters and
row counts. Reproduce it with `tools/audit_miriad_references.py` in bundled Python.

| Examples | FITS source | Coverage |
| --- | --- | --- |
| M33TestOne | Original `FRELLED_v5.0.2_reference/M33.fits`, 300×270×80 | Point, no position fit, negative/invalid profile measurements |
| M33TestTwo | Same original M33 | Pathological position fit, large uncertainties and historical fallback |
| VirgoGalaxyTestOne | `MiriadReference/AGESVC1_Virgo_h3_p2.fits`, 620×139×520 | Point and position fit |
| VirgoGalaxyTestTwo | Same Virgo | Sum and position fit, same target as TestOne |
| VirgoGalaxyTestThree | Same Virgo | Sum and position fit on another target |
| VirgoGalaxyTestFour | Same Virgo | Average, Hanning length 3, no position fit |

All six use default spectral coordinates and order −1. M33 has `Data Value`
brightness units, Virgo has `JY/BEAM`. Both carry circular beam dimensions and
legacy `FELO-HEL` spectral headers. Rest frequencies differ slightly:
1420405750 Hz versus 1420405752 Hz. Do not replace either with a rounded universal
constant during reference reproduction. The smaller M33 cube is not this fixture.

M33TestTwo reports an implausibly distant fit, overflowed width uncertainties and
a warning that it reverts to input coordinates. Its final comment also names
M33TestOne. Preserve this evidence but do not reproduce such a stale comment or
accept the fit in production. The diagnostic harness may reproduce the fallback.

## Source provenance and dependency map

Retrieved from [CSIRO Miriad](https://github.com/csiro/miriad/tree/1ef2e6e1cd56cfdbac23d8bf4c7162c1e673a73d)
at commit `1ef2e6e1cd56cfdbac23d8bf4c7162c1e673a73d`. Snapshot files, original notices
and the upstream LICENSE are retained under `work/miriad-reference/upstream/`.
The manifest records exact URLs and hashes. These are reference material, not
new runtime dependencies. The source inventory is also saved there.
The snapshot includes the task's common-block header, dimension template, axis
limits, memory declarations, physical constants and coordinate common block.

| Required behaviour | Retrieved source |
| --- | --- |
| Supplied task, extraction, baseline clipping, moments and widths | User-supplied `mbspect.for`, plus pinned upstream copy for comparison |
| Position fit and covariance wrapper | `src/subs/lsqfit.for` |
| LMDIFF/LMDIF, FDJAC2, QRFAC, LMPAR, QRSOLV, ENORM and KROUT | `src/subs/nswc.for` |
| Weighted polynomial fit | `src/subs/wpfit.for` |
| HCOEFFS, HANNSM and binomial helpers | `src/subs/hann.for`, `src/subs/gamma.for` |
| Beam area and flux normalization | `src/subs/getbeam.for` |
| Coordinate handling and spectral conversion | `src/subs/co.for`, `src/subs/cosubs.for` |
| FITS-to-Miriad interpretation | `src/prog/fits.for`, `src/subs/fitsio.for` |

Additional candidate numerical files retrieved during dependency discovery remain
in the snapshot and manifest. They do not establish extra implementation scope.
The upstream WCSLIB build file pins version 8.4 and its archive SHA-256. Its
coordinate calls must be compared with Astropy's WCS behaviour during M2, not
assumed identical to the unknown historical executable.

The supplied and upstream tasks differ. Their full
[145-line diff](../work/miriad-reference/mbspect-source.diff) is preserved. Changes
include whitespace, version plumbing, character lengths and comment help. Use the
supplied task as the behavioural authority, not an automatic upstream replacement.
There are also substantive differences: upstream writes spectral coordinates with
nine decimal places in exponential notation instead of five, and normalizes the
case of brightness units in `axes`. The supplied example spectra use the newer
high-precision column format. Consequently the examples govern AGES formatting,
while the supplied program and recorded differences guide numerical reproduction.

## Numerical contracts to carry into M2/M3

- Point extraction accumulates `sum(fac * data)` and `sum(fac**2)`, dividing by the
  latter. The beam factor uses the circularized product BMAJ×BMIN. It is not a
  conventional normalized weighted mean.
- Hanning uses normalized binomial coefficients and repeated endpoint values.
  Smoothing precedes the normalization performed in `axes`. NaN/flag handling
  therefore needs tests where valid spatial weights vary between channels.
- Baseline fitting makes five passes with two-sigma clipping. Mask comparisons
  exclude strictly interior samples. `wpfit` maps abscissae to [−1,1] and uses the
  Forsythe procedure, with mixed single/double precision operations.
- Polynomial sign controls plotting. Measurements/output use the fitted baseline
  subtraction regardless of sign.
- Position fitting uses a Gaussian plus DC offset. `lsqfit` sets EPSFCN=1e−3 and
  TOL=1e−6, maps solver status codes and separately computes covariance using
  finite differences and KROUT inversion. Do not substitute SciPy defaults without
  testing their numerical consequences.
- `GetBeam` distinguishes Jy/beam, Jy/pixel and other units. Preserve its relevant
  single-dish behaviour, including the supplied M33 unit case.
- `co` delegates spectral conversion to WCSLIB and maps Miriad internal units.
  FITS FELO handling and reference rest frequencies need intermediate comparisons.

## Comparison procedure and unresolved evidence

Parse fixtures into input settings, tagged measurements, unavailable messages and
three-column spectra. Compare numerical stages separately from the exact AGES
formatter. Derive tolerances from printed precision plus documented numerical
rounding, freeze them before acceptance and investigate larger differences
individually. Include synthetic coverage for modes absent from the six examples.

The original binary/library versions and converted `.mir` headers are not supplied.
These are not blockers to M1 and no extra source is currently requested. If M2
cannot reconcile a difference using the recovered source and original FITS, ask
for the smallest targeted reference run/header needed. Exact algorithm recovery is
not yet numerical parity. The AGES importer itself remains a user acceptance gate.
