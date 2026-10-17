# Basic queries, FITS operations and Spectral analysis help review — 16 October 2026

## Re-check — 17 October 2026

Re-read all three saved revisions and rechecked the relevant FITS masking/crop,
HTML index and shared catalogue-filter source. No help text or application code
was edited, and Blender was not run.

Rhys deliberately retains the concise Posfit tolerance description and omits the
instruction to change the FITS input path before using parameters with original
MIRIAD. These are accepted wording decisions, not outstanding requirements.
Rhys also accepts the concise query HTML description and Advanced Query
shared-settings wording. The two query points below are therefore historical
findings, not further acceptance requirements. The outstanding FITS clarification
is that masking tests actual region shape membership, while cubelet creation
uses the bounding box.

### analysis-queries.md

The cursor-query workflow, image-selector label, Modern NED type-filter exception,
shared FOV and most typos are addressed. Two substantive first-pass points remain:

- The local HTML file contains **links** to provider results, rather than the
  combined results themselves. The revised NED/SIMBAD sentence still describes
  combining results into a file, and the Images description still implies one
  locally generated page per region. "Opens query results, grouping the links in
  an HTML index when needed" is enough to resolve this without extra detail.
- Advanced Query also reuses the basic catalogue filters for structured queries
  against the standard NED/SIMBAD tables. Its final sentence now lists FOV and
  marker appearance but still excludes that shared behaviour.

The optional "catalogue" versus "survey" wording remains minor.

### analysis-fits.md

The Analysis source, edited-header use and replacement confirmation have been
added. However, the new bounding-box sentence has been attached to the wrong
operation. **Mask FITS uses region shape membership. Make FITS exports the
rectangular bounding box.** Move that sentence from Mask FITS to Make FITS.
This is the main correction needed before accepting the revised help.

### analysis-spectra.md

The revision adds the original documentation URL, connects automatic masks to
baseline fitting, identifies the Pre-Hanning kernel width and fixes the spelling
errors. Rhys's two explicit retained wording decisions above are accepted.
No further clarification of those points is requested. Remaining optional
file-layout/provenance details from the first pass are not an acceptance
checklist.

## First-pass review (historical)

Reviewed `help/analysis-queries.md`, `help/analysis-fits.md` and
`help/analysis-spectra.md` against the relevant external Python source, following
[TechGuide.md](../../docs/TechGuide.md). No help files or application code were
changed. Blender, network catalogue queries and scientific calculations were
not run. The original MIRIAD task documentation was consulted for the legacy
interface comparison. Native help-window layout was not checked. Line numbers
refer to the drafts reviewed on this date.

## analysis-queries.md

The four selectable query options, independent Objects catalogue selector,
accumulation of marker batches, image-provider list, Classic/Modern NED choice,
redshift/range controls and region-based FOV description broadly agree with the
source. The distinction between browser imagery and viewport survey maps is
useful. The following points need correction or a short qualification.

### Functional wording

1. **Lines 3, 9, 11 — HTML files versus links/results.** Basic queries open the
   providers' browser pages. FRELLED writes a local HTML **link index**, containing
   region entries and notes, rather than saving one HTML results file per region.
   One uncomplicated region can open its selected provider pages directly.
   Multiple regions, marker imports or unsupported browser filters show the
   local index. Suggested concise wording: "Open NED/SIMBAD search results for
   each selected region in your browser. Where needed, FRELLED groups the links
   in a local HTML page." Likewise, Images opens the selected survey's page.
   Do not imply the local index contains downloaded catalogue results or images.

2. **Line 19 — object-type filtering exception.** The selected types apply to
   SIMBAD browser queries and NED/SIMBAD marker imports, and compatible types
   can be passed to Classic NED. **Modern NED browser results are not
   object-type filtered.** This is a useful short exception to include:
   "Object-type filters do not apply to the Modern NED browser page."

3. **Line 27 — Advanced Query independence.** Marker appearance is not the only
   shared setting. Advanced queries also use Basic Query's **FOV**. Structured
   queries against the standard NED/SIMBAD tables also reuse its object types,
   redshift/range settings and SDSS/WISE-name exclusions. Custom-service
   conditions remain configured in Advanced Query. Suggested wording:
   "Advanced query has its own catalogue and condition controls, but shares
   'FOV' and marker appearance. Standard NED/SIMBAD queries also use the basic
   catalogue filters."

### Useful additions, if space permits

- **Cursor queries:** NED/SIMBAD/image searches also work with no region selected,
  centred on the 3D cursor. FOV 0 then uses 3.5 arcminutes. Objects imports still
  require a selected region. This exposes an existing useful workflow rather
  than an implementation detail.
- **Browser versus imported catalogue:** the NED/SIMBAD checkboxes choose browser
  searches. The "Objects catalogue" choice is independent. The draft already
  mentions the extra selector, but a short sentence would make that independence
  explicit.
- **Marker accumulation:** the existing statement is correct. There is a
  cumulative 1,000-marker limit per region. A repeated import can include
  duplicates. This belongs in a fuller workflow guide if the help stays short.
- **Filters:** the SDSS/WISE exclusions apply to imports, not the browser links.
  WISE includes AllWISE, CatWISE and unWISE name prefixes. No need to expand
  that family list in the introductory help.

### Typos and labels

- Line 11: `"Chosen images"` → `"Choose images"`, the displayed label.
- Line 13: `as this can be numerous` → `as these can be numerous`.
- Line 13: "catalogue", rather than "survey", for the Objects provider choice.
- Line 17: `flaky and unreliably` → `flaky and unreliable`.
- Line 19: remove the repeated `the` in `limit the the query results`.
- Line 21: `"Redshifts" restrict` → `"Redshifts" restricts`.

Evidence: `viewer/queries.py:25–28,55–114,159–249,295–381`,
`viewer/query_links.py:90–141,168–246,324–368`,
`viewer/query_catalog.py:18–21,62–103`, `viewer/query_markers.py:230–254`,
`viewer/catalogue_queries.py:246–271,306–321`,
`viewer/catalogue_services.py:245–261`.

## analysis-fits.md

The basic description of masking selected regions and exporting a cubelet per
region is correct. Both operations read the **Analysis FITS** file, which would
be useful to state once at the start.

### Mask FITS versus Make FITS

"Mask FITS" writes a new cube with voxel centres inside the selected region
shapes set to NaN. Rotations/scaling are accounted for. General edited geometry
must be a closed, consistently oriented mesh. The draft's short description is
adequate without all of those qualifications.

"Make FITS" uses each region's **rectangular bounding box**, not its exact
interior. This distinction is worth a sentence because users can select spheres
and rotated regions. It crops the cube and adjusts the WCS reference pixels to
preserve the coordinates of retained data.

The actual filename includes both the input basename and region name, e.g.
`M33_Name_001.fits`. A filename example would be useful, but the current
"using the region name" description is not wrong.

### Answers to the two draft questions

1. **Accepted header modifications are used.** Both operations read through the
   Analysis header overlay. Users do not need to overwrite the source FITS first.
   Cropping then updates dimensions and reference pixels for the new cubelet.
   Output writing also handles structural/scaling metadata for the exported
   arrays, so this is not a byte-for-byte header copy.

   Suggested help text: "Both operations use the Analysis FITS file and any
   header edits applied with 'Accept'. 'Make FITS' adjusts the resulting header
   for the cropped cube."

2. **Existing output files require confirmation.** FRELLED lists the existing
   destinations and asks whether to replace them. Cancelling stops that export.
   It does not automatically increment filenames. The Analysis input cannot be
   overwritten by either operation. Duplicate destinations within the same
   batch are rejected.

   Suggested help text: "If output files already exist, FRELLED asks you to
   confirm their replacement. Cancel to keep them. These operations cannot
   overwrite the Analysis FITS file."

Both operations let the user choose the destination. Defaults are beside the
Analysis FITS: `<source>_masked.fits` for Mask FITS, or an output directory for
Make FITS. They are not automatically redirected into the project folder.

No obvious spelling errors were found in this short draft. Replace the two
remaining questions with the answers above.

Evidence: `viewer/fits_export.py:13–113,126–175,178–211`,
`viewer/fits_operations.py:72–115,134–183,252–284,293–348`,
`viewer/fits_headers.py:199–208`.

## analysis-spectra.md

Direct FITS operation, extra position-fit checks, automatic controls, Pre-Hanning
as a declaration of prior smoothing, and Matplotlib plots with diagnostic values
agree with the implementation. The author's recommendation to use Full and
assessment of Quick's usefulness can remain. These are the material corrections.

### Automatic masks and spectral range (line 11)

The automatic masks are **baseline-fit exclusions**. They do not remove data
from the spectrum or deblend neighbouring sources. Suggested wording:

> Other regions with overlapping sky footprints can automatically mark spectral
> ranges to exclude from baseline fitting.

The overlap must be sufficient (currently three pixels in both spatial
directions), but that threshold need not be added to this concise help.
"Mask target profile" separately excludes the target profile and its margin
from the baseline fit, independently of the Mask Auto setting.

The symmetric x-range is centred on the region's **spectral midpoint**, not a
systemic velocity measured from the spectrum. Changing "region systemic
velocity" to "region's spectral centre" avoids implying an automatic line-centre
fit. Auto uses the equivalent of +/-2,000 km/s. With Auto off, Range supplies
the user-entered half-width. These numbers can remain tooltip/workflow detail.

### Position fitting (line 9)

The tolerance is the maximum **radial displacement from the input position in
original spatial pixels**, not an uncertainty threshold. One sentence identifying
that meaning would help. The implementation also rejects nonconvergence,
nonfinite parameters, invalid uncertainties and positions outside the extraction
area. Rejection fails that region rather than publishing the failed fit as an
accepted science result. The historical description of legacy failures is the
author's experience; the source review does not independently establish their
frequency. Avoid interpreting the added checks as a guarantee that every
astrophysically inappropriate fit can be detected.

### Pre-Hanning (line 13)

The distinction from Hanning applied to the extracted spectrum is correct.
Clarify what the input represents: the prior **smoothing-kernel length in
channels**, not the number of smoothing passes. Use 0 or 1 for none, or a positive
odd length. It adjusts the spectral-resolution estimate used in the ALFALFA-style
integrated S/N. It does not resmooth the cube or extracted spectrum.

Detailed assumptions about resampling, covariance and the S/N estimator belong
in later scientific documentation rather than this panel help.

### Full, Quick and original MIRIAD compatibility (lines 17–21)

Full writes a separate `<region>_mbspect.txt` parameter file **and** a combined
`<region>_logspec.txt` containing the inputs, measurements and spectrum. Quick
writes the parameter file and provenance without the combined scientific text
product. Both perform the extraction/measurement calculations, print the
measurement report, and support the selected plotting mode. PNG/Postscript
outputs can therefore also exist with Quick. Avoid an absolute claim that its
only file is the parameter file. A short replacement is "Quick saves the input
parameter file rather than the combined results file."

The parameter record **cannot be used unchanged with original MIRIAD**. Its
`in=` field points to the Analysis FITS file, while original mbspect requires a
MIRIAD image. At minimum, that source must be converted and the input path
changed. The current record is MIRIAD-style, not an assurance of direct use
across all spectral conventions. The original task's input requirements are in
the [official mbspect help](https://www.atnf.csiro.au/computing/software/miriad/doc/mbspect.html).

The introduction should link that documentation instead of only saying it is
available online. The native panel intentionally omits some legacy options, so
the original help should support the controls actually present in FRELLED,
without implying complete interface parity.

### Useful workflow additions

- Outputs go under project `Mbspect/<region>/Results/`, with per-run provenance
  and diagnostics under `Diagnostics/`. This is useful for finding files.
- A later run updates the region's current Results products, so a Quick run
  can remove an earlier Full results text file from Results. A fuller workflow
  guide should explain retaining exports before rerunning when needed.
- The panel also has "Cancel / close plot", "Open results folder", "Cursor to
  fit" and "Move to fit". Brief descriptions would be useful, particularly that
  a fitted position is not applied to the cursor/region automatically. They
  need not be covered as part of the current differences-only introduction.

### Typos

- Line 13: `msbpect` → `mbspect`.
- Line 13: `NOT the same the regular` → `NOT the same as the regular`.
- "Running the analysis" would describe this operation more naturally than
  "Running the query", though that is an optional wording choice.

Evidence: `viewer/spectrum_ui.py:74–123,136–175,345–365,395–436,446–530`,
`viewer/spectrum_controls.py:152–205`, `viewer/spectrum_science.py:303–342,380–426`,
`viewer/spectrum_position.py:63–86`, `viewer/spectrum_snr.py:14–95`,
`viewer/spectrum_ages.py:73–119,218–290`,
`viewer/spectrum_worker.py:70–137`, `viewer/spectrum_job.py:61–105,143–171`,
`viewer/spectrum_plot.py:127–159`.
