# FRELLED 6 roadmap

A short working plan, revised together as development proceeds. Updated  12th October 2026.

**Current position: Phase 1 core complete; Phase 2, Stages 5–10 complete and accepted by Rhys.**

## Phase 1 — Basic data viewing

| Stage | Scope | Status |
| --- | --- | --- |
| 1 | Planning and preparation | Complete |
| 2 | Basic 2D/3D viewer | Complete |
| 3 | Advanced volumetric viewer: multiple volumes, controls, velocity map | Complete |
| 4 | Viewer completion: auto-import, quick preview, optional 2D heightfield | Complete |

Phase 1 is regarded as **core complete**. This reproduces all of the menus and functionality of FRELLED 5's "FITS Display" menu (except for the "Help and changes" tab, which is no longer needed). 
**Key improvements and developments :**
- Substantially better loading and display performance allowing for larger files (intrinsic file size limit removed)
- Ability to export the data using its full range and alter the display parameters in real time afterwards : thus, in principle the data need be exported only once
- Multi-volume display now has a much more intuitive GUI and can support n-volumes rather than two
- Not only the data range but its brightness, contrast, linear/log stretch, and colour schemes can be interactively changed in real time in a highly responsive way
– Data exported in 2D or 3D mode can be re-used automatically in the other mode, rather than requiring a separate export
- "Load data" checks the cache for data already exported with the given parameters and skips the export if it's found
- A centralised data repository allowing selecting FITS files from anywhere, with no need to create an entirely new directory holding all the Blender files. However, the latter is possible if users want to modify the source code without affecting all their FRELLED files

What's **still needed for phase 6** (deferred pending further developments) :
- Benchmark performance in a comparable way to the tests run for FRELLED 5
- Test, define, and where possible improve the colour precision when exporting over large data ranges, especially when dealing with logarithmic stretches and/or negative values
- Related to the above : cache management. If the user exports data with only slightly different parameters, a new copy of the data is produced. This may lead to spiralling image caches, so the above tests should allow us a strategy for when loading data should decline the export; we may also need cache-clearing tools

## Phase 2 — Analysis menu

| Stage | Scope | Status |
| --- | --- | --- |
| 5 | WCS and pixel axes; changing coordinate schemes | Complete |
| 6 | Navigation tools | Complete |
| 7 | Region setup | Complete |
| 8 | Region maps and controls   | Complete |
| 9 | Query external databases (including overlays)       | Complete  |
| 10 | Native FITS operations and Miriad-compatible spectra | Complete  |
| 10a | GUI revision | Complete |
| 10b | UX revision | Complete   |
| 10c | Additional features | Complete |

Stage 9 is complete and accepted, see [Implementation and checks](FRELLED%206/docs/ADVANCED_CATALOGUES.md) for details. NOIRLab and HEASARC inclusion are deferred. Observation-record searches, including ESO/ALMA, also remain deferred.
Stage 10 is complete and documented the [Miriad Roadmap](docs/MIRIAD_ROADMAP.md). One planned improvenemt to the position fitting was not implemented as this was found to be unnecessary, however further testing on faint sources would help. This can be incorportated into general developement and testing rather consituting a distinct stage in its own right.

Finalising Phase 2 :
– Create the help file content and have Codex review it. Remember to record in help documentation that users can use "+" next to "FRELLED" to add a standard Blender workspace; can't import simple WCS mask files (yet); and how how to dismiss the GUI toolbar if raised accidentally.
– **Do a file cleanup**. The directory is now several GB in size which is getting quite hefty.
– Use Git for local project management to ensure easy reversibility, containing only the essential FRELLED files and documentation. A separate testing directory will be used for tests, including the cached images.
– Put this on GitHub. This will be for backup purposes only. It does not constitute a release and does not obviate phase 6.
– Timeline should update view using XY/XZ/ZY buttons in 2D mode so that the available range is clear


**Key improvements and developments :**
-  Better support for smaller coordinate intervals
-  Resolving sources now includes redshift, if available
-  Axes can be redrawn for a better display of their labels based on the current view orientation
-  Regions now preserve the scaling and rotation when saving their WCS files. A separate "QuickCat.txt" file is produced for easier human inspection
-  CHECK : All regions can now produce maps and suchlike, using their bounding box sizes
-  Wireframe regions are displayed with the region's colour. Hybrid display mode was removed as this is now unnecessary (BUT I still think the standard  wireframe display may be unclear when selected)
-  (Un)select now functions more intuitively when the counter is 0
-  Isosurfaces now have no horrible artifacts in the real time display
-  All maps are generated MASSIVELY faster compared to FRELLED 5; colours and CTF can be altered in real time (though contours must be regenerated)
-  Contours can use the data level to set their colour, as an alternative to spectral position
-  **OVERLOOKED SUM FLUX ! NEED TO IMPLEMENT THIS !** Isosurfaces can just sum everything over their specified level
-  External queries now support SIMBAD, VizieR, and many other databases. Both queries and internal maps now support many more external image databases than just SDSS, e.g. Legacy Survey, GALEX, 2MASS, DSSS2, PanStarrs
-  Can now import external queries as labelled marker objects to give an idea of what's already known in the literature
-  Masking and creating FITS cubelets now directly supported without external MIRIAD installation
-  Mbspect-like tool directly included for spectral measurements. Gives results identical to mbspect for single-dish data. More powerful plotting tool includes on-screen diagnostic parameters, toggles for visual elements, and a plot browser to show results from different regions
-  Auto-update coordinates option for easier inspection (previous manual update mode still the default)
-  Includes a full FITS header editor. While modern astropy/spectral-cube are much more robust than the versions available to FRELLED 5, this still provides a useful fallback for problematic files

## Phase 3 — Figures menu

| Stage | Scope | Status |
| --- | --- | --- |
| 11 | Global colour and grid options | – |
| 12 | Region annotations: text labels and objects | – |
| 13 | Region and figure management | – |
| 14 | Basic region figures: cameras rendering selected areas with annotations and other features | – |
| 15 | Turntable animations | – |
| 16 | Animate all interpolatable values through the GUI and external scripts | – |

Consider allowing region axes to support all the major orthogonal projections rather than just the sky view, thus making them useful for PV diagrams.
Camera clipping should be auto-calculated and GUI-adjustable.
Region axes could be plotted using offset or even physical coordinates, which would be useful for very small cubes and physical interpretation.

## Phase 4 — N-bodies and vectors

Stages to be decided. Explore using Blender's particle system to display N-bodies, SPH particles and 3D vectors. Check the available Blender mechanisms when this phase is scoped.

## Phase 5 — Developer tools and final features

Stages to be decided. Custom/standard Blender and FRELLED GUI visibility; object visibility; modal operator; clearing the scene; special parameters. Rethink the old tools for the new volumetric architecture and incorporate useful ideas that emerge along the way.
– Contour/surface vertex limit can go here
– External survey image size limit can go here
– Selectable main axes
– Number of segmentiation maps allowed before forcing a user choice
– Toggle standard Blender tool shelf tabs
– Number of marker objects when importing from online catalogues
– Verbose mode that restores warning messages in the console
– Button to limit the number of cores allowed when exporting images

We can also consider **final features** left over from the earlier FRELLED 5 roadmap. These do not necessarily need to be implemented, we could instead decide to defer them to a post-6.0 release (see below).
– Support 2D FITS files
– Quick Preview in 2D mode should only export a single image
– HTML queries should be sorted by region name (maybe already done)
– Error trapping for WCS calculation fail (maybe already done)
– Support 4-axis cubes
– Camera clipping distance as a GUI parameter
– Screen colours should refresh correctly on loading (this will almost certainly happen automatically in phase 3 anyway)
– Isosurface colour of single levels should update instantly (or with apply changes), not require regeneration
– Isosurface error trapping, consider just plotting the lowest value if min > max (or reverse colour scheme ?)
– Have object (not just regions) export/imports button. These will produce lists of objects (regions, annotations, maps), saved to text file. The import will use this so that other FRELLED files can append them. Good for backwards-compatibility and general transfers
– Have option to plot axes as offset rather than absolute coordinates, good for small cubes ! Also physical units
– Sum flux with isosurfaces could just use total above value, no need for geometry (except bounding box)
– Check ChatGPT's ideas for showing peak flux along the line of sight
– Point cloud mode
– Control number of slices visible in 3D view with timeline and numerical button !
– Sparse sampling with median averaging of skipped slices for more accurate results ?
– Pseduo lazy loading : load low-res textures for a quick preview of large cube, then allow subset selection where can reload data at full res
– Message box showing last statement; save all messages to a log file
– Ability to specify volume to load if larger than supported
– Renzograms as single objects to avoid generating thousands if doing multiple regions
– Use unmasked range to set y-limits for mbspect, this will help avoid the Milky Way problem
– Renzograms lock to visible XY channel in 2D mode toggle
– Import simpler region files !

Others from **pre-beta testing :**
– No real need to rebuild the 3D display when reodering files in multi-component mode
– Multi-component mode in 2D

## Phase 6 — Release
Documentation ! Ideally, internal help files which open in some kind of native Blender window, which can be re-used online in a wiki or readthedocs (or other) so we don't have to maintain separate versions. Internal help files are the absolute minimum requirement.
Choose the simplest installation approach for users on each operating system (INCLUDING MAC). Consider a self-contained Blender distribution with Python dependencies pre-installed, a FRELLED add-on that installs the required modules, and other practical options. Test all features using FITS files from a wide varierty of sources to ensure headers don't cause unexpected loading problems.
Give it a proper license.

– Technical documention describing some key low-level stuff. Examples : opacity accumulation (see DISPLAY_HELP_REVIEW.md)
– Overview documentation including example workflows
– Document syntax of BlenderMask and WCSMask

## Final considerations (possibly for a 6.X release)
Perhaps allow loading very large cubes, or quick previews or more standard-sized cubes, using low-resolution PNGs which will consume far less graphical memory. Maybe allow loading a subset at high resolution as a sort of crude AMR.
Support for truly 2D FITS files ?
QuickPreview in 2D mode could export just a single image.
Ensure that the HTML external query pages are sorted by region name.
Support 4-axis cubes.
Any way to show the peak value along the line of sight rather than the sum of values ? Check ChatGPT's previous answers. Maybe not possible in real time, but as a render it might be... give this one to Astra on max, if necessary. 
Sparse sampling could use median of slices rather than individual slices, may give more accurate results.
Split views to show 2D/3D at once, or volume + isosurface or multiple maps/spectra together, for maximum analysis capabilities. Consider what CARTA have done and how people actually use it.
Interoperability with SoFiA but also other packages e.g. DS9.
Fully scriptable ?
Opt-in diagnostic telemetry to assess what users are actually doing.
Auto-optimised marker object positions, based on data density.
Access to observational archives as well as detection/catalogue data; ALMA archive in future should support direct line queries; include NOIRLab and HEASARC for catalogues and ESO/ALMA for observational records
Auto-generated multiple maps with survey images e.g. renzograms + moment map contours etc. One single "multi map" option for common standards with image survey selector. Opens results in a new panel similar to that used for spectra.


## Changes to the original plan

- **15 September 2026:** implement the accepted Stage 5 plan: independent Analysis source, editable rest frequency and spectral conventions, Native/ICRS/Galactic sky conversion, independent boundary ticks and renderable whole-cube axes with live stretch. Numerical, lifecycle, native-view rendering and M33 panel checks passed; user acceptance and wider release coverage remain pending. Detailed validation and test incidents are linked above.

- **12 September 2026:** replace the five-stage outline (inventory/baseline → feasibility → small complete viewer → feature migration → release preparation) with these six phases. The first three original stages are complete and map to the new Phase 1, Stages 1–2. The large feature-migration stage is now divided mainly by the FRELLED 5 GUI menus; release preparation becomes Phase 6.
- **12 September 2026:** correct the accidental numbering gap: Region maps and controls is Stage 8, and subsequent stages continue through Stage 16.
- **12 September 2026:** deliver Stage 3 spectral stretching and shader-based velocity colours together. Enable and palette selection are live; the old Update button is omitted. Stretch is shared across modes, while velocity appearances are separate. Multi-volume display stays outstanding.
- **12 September 2026:** refine viewing coordinates for later navigation: native Front shows sky XY, Top shows XZ; spectral direction is Blender Y. Each image pixel spans one unit; image n is positioned at n along its perpendicular axis, with spectral stretch anchored at zero.
- **12 September 2026:** plan the remaining Stage 3 multi-volume work, including two-file colour/opacity mode. Rhys confirms already aligned inputs and simultaneous 2D overlays. Renderer selection remains conditional on experiments.
- **13 September 2026:** complete the authorized three-renderer experiment step using structured 100³ cubes and M33 derivatives. Separate stacks fail relative colour ordering; interleaving displays eight volumes; shared planes are faster at two/four but exceed the tested shader's sampler limit at eight. Preserve the measured trade-offs for Rhys's decision; no production multi-volume code or backend choice yet.
- **13 September 2026:** Rhys selects interleaved planes and authorizes independent volumes only. Implement 3D/2D overlays, compact selected-volume controls, independent appearances and staged rebuilds. Bounded rendering, lifecycle and GUI checks passed; user feedback remains next. Two-file component mode is explicitly excluded from this update.
- **13 September 2026:** Rhys accepts multi-component mode and the corrected tooltip titles; update the selector descriptions and mark Stage 3 complete. Implement Stage 4 Auto import (full-range export, 50th/95th-percentile live opacity, default single-volume 3D settings) and Quick preview (shortest projection, existing settings retained). Tiny real-worker, lifecycle, rollback, cache and actual-panel checks passed. Defer 2D heightfield at Rhys's request.
- Future edits should briefly record changes of scope or order here. This is a planning aid, not authorization to implement every listed feature. Detailed implementation and validation remain in [docs/CURRENT.md](docs/CURRENT.md) and its linked reports.
