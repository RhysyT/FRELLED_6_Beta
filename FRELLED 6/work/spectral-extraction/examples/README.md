# M2: three independent MIRIAD comparison runs

Run these in a fresh working directory containing the MIRIAD cubes, or replace
the `in=` paths. If conversion is needed, use MIRIAD `fits op=xyin` on the exact
FITS files listed below. In particular, use the original **300 x 270 x 80 M33**,
not `AGESM33_Smaller.fits`. Do not resample, regrid or change beam/rest headers.

All commands omit position fitting and measurements. `log=` writes the
three-column spectrum directly. No graphical device or AGES wrapper is needed.
Use fresh log filenames, since MIRIAD refuses an existing log.

Coordinates and masks are in km/s except case 3, where they are in **MHz**.
Negative `order` selects baseline-subtracted display. `order=-0` explicitly
enables a constant baseline. It must not be omitted or changed to a blank.

## 01_M33_point

FITS input: `FRELLED_v5.0.2_reference/M33.fits`.

```text
mbspect in=M33.mir coord=1:34:0.0,30:40:0.0 width=25,25 yaxis=point xrange=-2309.63,1690.37 hann=1 order=-1 mask=-376.81,-242.46 log=01_M33_point_mbspect.txt
```

Python output: [01_M33_point/spectrum.txt](01_M33_point/spectrum.txt).

Expected 80 rows, channels 1 through 80.

## 02_Virgo_sum_radio

FITS input: `MiriadReference/AGESVC1_Virgo_h3_p2.fits`.

```text
mbspect in=AGESVC1_Virgo_h3_p2.mir coord=12:48:20.76,8:28:30.72 width=23,23 xaxis=radio yaxis=sum xrange=400,2800 hann=5 order=-2 mask=680,1350 log=02_Virgo_sum_radio_mbspect.txt
```

Python output: [02_Virgo_sum_radio/spectrum.txt](02_Virgo_sum_radio/spectrum.txt).

Expected 466 rows, channels 36 through 501.

## 03_Virgo_average_frequency

FITS input: `MiriadReference/AGESVC1_Virgo_h3_p2.fits`.

```text
mbspect in=AGESVC1_Virgo_h3_p2.mir coord=12:13:0.29,7:2:40.11 width=13,13 xaxis=frequency yaxis=average xrange=1407,1418 hann=3 order=-0 mask=1409.2,1412.0 log=03_Virgo_average_frequency_mbspect.txt
```

Python output: [03_Virgo_average_frequency/spectrum.txt](03_Virgo_average_frequency/spectrum.txt).

Expected 451 rows, channels 30 through 480.

## Return for comparison

Return the three `*_mbspect.txt` files, plus console output if there are warnings.
The MIRIAD version and converted cube header (`prthd`) are helpful if results differ.
Compare matching channel numbers and coordinates first, then intensities.
Percentage errors near zero are misleading, so report absolute differences,
RMS differences and differences relative to peak absolute intensity as well.

`FRELLED 6/tools/compare_spectra.py --python <spectrum.txt> --miriad <log.txt>`
produces those metrics with the bundled Python interpreter.

These are diagnostic text products. AGES log formatting and parameter measurements
remain later milestones. No numerical acceptance is implied for cases 2 and 3
until the new MIRIAD runs have been compared.
