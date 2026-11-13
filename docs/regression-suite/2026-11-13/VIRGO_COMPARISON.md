# Supplied Virgo comparison — 13 November 2026

Rhys supplied `FRELLEDSpectrum.txt` and `MiriadOriginal.txt` from a new comparison
of internal FRELLED and original MIRIAD `mbspect`, using
`AGESVC1_full_h3_p2_Subset`, Point extraction and position fitting. He considers
the differences physically insignificant and requested a bounded check against
the internal validation history, rather than an extended investigation.

The files are retained unchanged under [virgo/](virgo/), with hashes, numeric
comparison metrics and differing tagged headers in [comparison.json](virgo/comparison.json).
Formatting differences, including `Spectral_axis`, were ignored. No FITS cube,
Blender session or MIRIAD executable was run. No implementation/tests changed.

## Direct comparison

Both tables have 739 rows and three columns. Channel numbers match exactly.
Maximum spectral-coordinate difference is approximately `1e-6 km/s` at the
printed precision. The largest intensity difference is `3.61e-5 Jy`, or
**0.098919% of the MIRIAD peak**. RMS intensity difference is `4.80510e-6 Jy`.
Thus the curves are visually very close, but not numerically identical.

| Quantity | FRELLED | MIRIAD | Difference relative to MIRIAD |
| --- | ---: | ---: | ---: |
| Position-map peak uncertainty | 0.069474 | 0.069813 | -0.486% |
| RA position uncertainty (arcsec) | 1.659 | 1.670 | -0.659% |
| Dec position uncertainty (arcsec) | 1.835 | 1.849 | -0.757% |
| Major axis (arcsec) | 376.522 | 376.968 | -0.118% |
| Minor axis (arcsec) | 254.379 | 254.852 | -0.186% |
| Major-axis uncertainty (arcsec) | 5.269 | 5.315 | -0.865% |
| Minor-axis uncertainty (arcsec) | 3.545 | 3.568 | -0.645% |
| Position-map integrated flux | 12.57 | 12.61 | -0.317% |

Declination differs by 0.41 arcsec, about 0.22 of MIRIAD's quoted Dec fit error.
Major/minor axes differ by 0.446/0.473 arcsec, about 0.084/0.133 of their quoted
errors. Offset differs by 0.0049: about 9.94% of its small fitted value, but only
0.31 of its quoted 0.0158 uncertainty. These ratios describe scale, not an
independent statistical significance test of fits to the same data.

The printed spectral maximum changes from 0.036 to 0.037 Jy because the actual
peaks, 0.0364944 and 0.0365037 Jy, fall just below/above the 0.0365 rounding
boundary. This apparent jump is formatting amplification of a small difference.

## What was previously accepted

[The accepted M3 report](../../../FRELLED%206/docs/SPECTRAL_MEASUREMENTS.md)
explicitly identifies two implementation differences:

1. SciPy MINPACK LMDIF uses double solver arithmetic, whereas the recovered
   NSWC solver uses single-real arithmetic. The callback still uses REAL values.
2. The covariance follows the original finite-difference construction, but its
   matrix is inverted with NumPy in double precision and rounded back to REAL,
   rather than using MIRIAD's KROUT routine.

The report also explains that an accepted fitted position changes the beam
weights for Point extraction. A slightly different fitted centre can therefore
change both the spectrum and its downstream moments/widths. Sum/Average do not
have that dependence on fitted centre. Current `spectrum_position.py` retains
the documented solver/covariance implementation.

These are credible mechanisms for small fit and uncertainty differences, not
proof of the exact cause in this new target. The original accepted reference
fixtures agreed much more closely: the Point spectrum differed by 0.000104% of
peak, with a major-axis difference of 0.000577 arcsec. Their tolerances were based
on printed half-units plus eight REAL epsilons, not blanket percentage budgets.
The present differences exceed that old level of agreement. They must not be
described as a pass of those tolerances or an already accepted discrepancy of
the same magnitude.

## Bounded conclusion

No new regression is established by this different target. Known differences in
nonlinear fitting and covariance are a plausible explanation, while the exact
contribution of solver behavior versus input `.mir`/FITS conversion or other
details is unverified from these logs alone. No new tolerance was introduced.
Rhys accepts the scale of these differences. Keep the pair as evidence. No
further diagnosis, fitting change or new tolerance is required.

Rhys also confirms that rendered axes behave exactly as expected. That item is
closed as a manual acceptance concern, without claiming the old automated
six-face script was executed.
