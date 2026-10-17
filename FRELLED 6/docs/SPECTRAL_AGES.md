# M4 — AGES text products

Implemented 7 October 2026. **Accepted by Rhys on 8 October after successful
catalogue-script validation.** M5 plotting is now implemented separately, with
visual acceptance pending. M6 Blender integration has not begun.

## Interface and files

`viewer/spectrum_ages.py` is the authoritative formatter, independent of Blender,
plotting and the readable terminal report. `viewer/spectrum_worker.py` accepts
`--save-mode quick|full|diagnostic`. The default remains `diagnostic`, preserving
the M2/M3 interface. Use a new `--output` directory for every job.

- Quick runs the same extraction, fit and measurements, then saves
  `Mbspect/<name>_mbspect.txt`. Its separate `<name>_provenance.json` records inputs
  and source/software provenance only. It saves no measurements or spectrum.
- Full additionally saves `Mbspect/<name>_logspec.txt`, with commented inputs,
  tagged measurement report and the baseline-subtracted spectrum. Full provenance
  includes native settings, metadata, measurements and position-fit diagnostics.
- Diagnostic mode still saves NPZ, JSON and the simple three-column spectrum.

Both AGES modes retain job `request.json` and `status.json` records outside
`Mbspect`. Failed fits retain their established failure report/status, including
terminal-only fallback measurements when appropriate, but create no AGES product.
In a batch, per-region job records live in `region-NNNN`, with all accepted AGES
files together in the job's root `Mbspect` directory. Consumers must require a
region's **complete** status. A batch can correctly have `partial_failure` while
other regions complete.

A single request can contain `name`, or use `--name Object_001`. A batch assigns
names to its individual region objects. Names are preserved, not silently altered.
Unsafe filenames and case-insensitive batch collisions are rejected. Existing
Quick, Full or provenance files for that name block publication, preventing a
stale Full file beside a new Quick. Rendering finishes before files are created.
Exclusive writes prevent overwrite races, and write failures remove only the
new files produced by that invocation.

## Compatibility contract

The reference inputs are the immutable six historical logs, the exported
`MiriadQuickButton.py` / `MiriadFullButton.py`, supplied `mbspect.for`, and the
pinned newer source described in the [reference audit](MIRIAD_REFERENCE_AUDIT.md).
No MIRIAD executable was run for M4 validation.

Input key order is `in`, `out`, `coord`, `width`, `xaxis`, `yaxis`, `xrange`,
`yrange`, `hann`, `order`, `options`, `profile`, `mask`, optional `clip`, optional
`device`, `log`, `comment`. Empty values retain one space after `=`. The historical
GUI did not expose `clip`, so it is omitted for native default settings, but
preserved when supplied or nonzero. Explicit legacy parameter spellings are
retained. Native requests derive equivalents, including no baseline, zero order,
negative zero, masks and equatorial coordinates. Native-only controls such as
position tolerance stay in provenance. Positions use two decimal places in
sexagesimal seconds, with proper carry, RA wrap and signed sub-degree declination.

Full's input section comments each non-comment line exactly once. Measurement
identifiers, section order, headings, punctuation, spacing, numeric field widths,
precision and unit abbreviations match the fixtures. Average Jy/beam is written
as `Jy/b`. Optical default output is labelled `FELO`, not the native WCS `VOPT`.
Explicit spectral conventions keep their legacy keyword spelling. Channel units
are `chan`, with integrals labelled `*chan`. Position errors and peak/offset
values use the source's Fortran F/G field rules, including overflow stars.

Spectrum rows follow `(1PE12.5,3X,1PE18.9,3X,1PE12.5)`: **48 characters**,
ordered channel, spectral coordinate, intensity. They retain nine decimal places
in exponential spectral coordinates, following the fixtures rather than the
older supplied source's five. Values always use the residual, independent of
display baseline choices. Product files use UTF-8 without a BOM and deterministic
CRLF line endings, as in the supplied Windows fixtures. No native explanatory
headings or diagnostics are added to the AGES text.

Documented differences from literal fixture bytes:

1. `in=` and `#File:` identify the actual Analysis FITS path instead of pretending
   to use the historical `.mir` dataset. For a real MIRIAD rerun, substitute the
   corresponding MIRIAD dataset in the input file.
2. Three Virgo fixtures contain `#BPA=0.0` where the source prints
   `#      Width minimiser:`. Rhys confirmed on 7 October that he did not edit
   those files, does not know why BPA appeared, and considers omission the safer
   choice pending careful checking. The writer uses the source's heading and
   omits BPA. Verify this explicitly with AGES.
3. Virgo TestTwo's spectrum comment names TestOne despite its input comment
   naming TestTwo. New output consistently uses the actual input comment.
4. Numerical values reflect the accepted native calculations, with the previously
   measured small arithmetic differences from MIRIAD. Exact formatting does not
   imply numerically byte-identical results.

Unavailable widths retain the exact `Unable to determine ...` warnings. Both
missing maximised widths omit that table. The source prints the minimised table
only when both widths are available, which this writer preserves. For a partially
available maximised table, an unavailable slot is a right-aligned `NaN`, never a
fabricated zero or an uninitialized Fortran value. Undefined moments similarly
retain three numeric slots containing `NaN`. No supplied accepted fixture has
these latter undefined cases, so their downstream handling needs user validation.
Detailed reasons remain in Full provenance. Entirely unavailable/disabled spectral
analysis and rejected position fits cannot produce either mode's AGES products.

The original M4 examples performed no plotting and record `plotting_performed: false`.
Historical `device=/XSERVE` values remain recorded inputs. The new explicit
`--plot-mode` controls [M5 plotting](SPECTRAL_PLOTTING.md), independently of AGES
saving. Its provenance distinguishes automatic files from a deferred graphical
preview. AGES text formatting is unchanged.

## Validation and examples

**120 M4 checks passed**, recorded by
[`latest-checks.json`](../work/ages-products/latest-checks.json). The harness is
`tools/check_spectrum_ages.py`.

- All eight original fixture hashes match M0, resolving the moved Virgo FITS in
  `MiriadReference/Comparisons` without changing its contents.
- All five accepted fixture layouts match exactly after the three explicit text
  exceptions above, when fed independently parsed reference numbers. This tests
  formatting separately from numerical differences. Quick input order, blank
  values, Full comment prefixes, all headers and every spectrum row are covered.
- Native conventions, baseline sign/zero handling, coordinate carry and negative
  zero, fixed/G numeric fields, unavailable slots, residual/display separation,
  filename guards, no-overwrite behavior and partial-write cleanup are covered.
- True worker batches in both modes reject M33, continue to Virgo, save the
  expected files and keep measurements/spectra out of Quick products.
- Regression checks passed: **173 M2**, **141 M3**, **32 failure reporting**.
  [`numerical-references.log`](../work/ages-products/numerical-references.log)
  records the five historical numerical comparisons and M33 rejection. Numerical
  thresholds remain the previously established printed precision plus REAL
  rounding budgets, with no relaxed tolerances or scientific algorithm changes.

The only extraction-module additions are metadata for the initial sky position
and whether the requested spectral range was clipped. They allow the formatter
to serialize native positions and reproduce the historical range warning.

[`examples/README.md`](../work/ages-products/examples/README.md) links the ready-made
Quick and Full files and rerun commands. Both batches use the six original
requests: five regions complete and M33TestTwo intentionally fails. The native
examples were generated through the actual worker, not from parsed fixture
measurement values. `tools/prepare_ages_examples.py` reproduces them in a new
directory. The next action is Rhys's comparison and real AGES parser/upload check.
