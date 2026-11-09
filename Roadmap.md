# FRELLED 6 roadmap

Basic outline of the development plan, continuously revised as implementation proceeds. AI agents should not use this except for consultation. This roadmap does not constitute authorisation to implement every step.

**Current position 08/11/2026: Phase 4 core complete and backed up on Gitub. Phase 5 in progress. Currently adding the final set of minor features and UX adjustments.**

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
- Supports 4-axis files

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

Phase 2 is core complete, reproducing and improving the key functionality of FRELLED 5's "FITS Analysis" tab. Some aspects are deferred to phase 5/6 in order to ensure progress is maintained; deferred aspects are mainly cosmetic, UX, and general minor changes rather than substantial new features.
The possibility of improving mbspect's fitting routine was rejected. In tests, all plausible sources have position fitting succeed with small shifts when the width of the masking box is used. There is no apparent benefit to insisting the width of the box is 5. Better error trapping is implemented though.
VC1 Subset file has one case of posit fail (object 7) but this is definitely not real.

**Key improvements and developments :**
-  Better support for smaller coordinate intervals
-  Resolving sources now includes redshift, if available
-  Axes can be redrawn for a better display of their labels based on the current view orientation
-  Regions now preserve the scaling and rotation when saving their WCS files. A separate "QuickCat.txt" file is produced for easier human inspection
-  **CHECK :** All regions can now produce maps and suchlike, using their bounding box sizes
-  Wireframe regions are displayed with the region's colour. Hybrid display mode was removed as this is now unnecessary; thicker outlines make selection clearer
-  (Un)select now functions more intuitively when the counter is 0
-  Isosurfaces now have no horrible artifacts in the real time display
-  All maps are generated MASSIVELY faster compared to FRELLED 5; colours and CTF can be altered in real time (though contours must be regenerated)
-  Contours can use the data level to set their colour, as an alternative to spectral position
-  External queries now support SIMBAD, VizieR, and many other databases. Both queries and internal maps now support many more external image databases than just SDSS, e.g. Legacy Survey, GALEX, 2MASS, DSSS2, PanStarrs
-  Can now import external queries as labelled marker objects to give an idea of what's already known in the literature
-  Masking and creating FITS cubelets now directly supported without external MIRIAD installation
-  Mbspect-like tool directly included for spectral measurements. Gives results identical to mbspect for single-dish data. More powerful plotting tool includes on-screen diagnostic parameters, toggles for visual elements, and a plot browser to show results from different regions. It also includes robust error trapping with an adjustable position tolerance for position fitting.
-  Auto-update coordinates option for easier inspection (previous manual update mode still the default)
-  Includes a full FITS header editor. While modern astropy/spectral-cube are much more robust than the versions available to FRELLED 5, this still provides a useful fallback for problematic files

## Phase 3 — Figures menu

| Stage | Scope | Status |
| --- | --- | --- |
| 11 | Global colour and grid options |  Complete|
| 12 | Region annotations: text labels and objects |    Complete|
| 13 | Region and figure management | Complete |
| 14 | Basic region figures: cameras rendering selected areas with annotations and other features | Complete     |
| 15 | Turntable animations | Complete |
| 16 | Animate all interpolatable values through the GUI and external scripts | Complete|
| 17 | Issues encountered during development | Complete|

**Key improvements and developments :**
- Project-asset structure. Users can create a project folder which all the data associated with the project (except the FITS file itself) will be stored, making file maintenance much easier. Links to image files are stored in a shared centralised cache so that renegerating images is not necessary if the same export settings were used.
- Currently, if the data is exported before creating the project folder, images are copied from a default directory without deleting the originals (probably should just have them moved and update the shared links).
- Each new project has its own launcher (.cmd file).
- Can alter the region axes labels separately from the numerical labels and also adjust the label-number gap. Colour bar labels also controllable.
- Saving figures can now clip the view of the FITS file to within the region bounding box, without affectin the display of other components.
- Can now clip the FITS view in both 2D and 3D to the data within the bounding box of a region. In 3D, this means easier ways to restrict the view of the data to avoid obscuration. In 2D, this means kvis-style plots without having to set up special maps.


## Phase 4 — N-bodies, SPH particles, and vectors

Prototyping has already found a suitable basic implementation strategy. Stages 20–23 inclusive can proceed using synthetic particle and vector data. Stage 23 may be deemed complete even if fuzzy particles are found not to overlay correctly with FITS volumes : the point is to test and document to ensure users are properly informed. Stage 25 will include miscellaneous issues encountered during testing and pushing to GitHub. 

Stage | Scope | Status |
| --- | --- | --- |
| 18 | Prototyping and feasibility    |  Complete  |
| 19 | GUI design  |  Complete   |
| 20 | N-bodies  |  Complete   |
| 21 | Fuzzy particles  |  Complete
|
| 22 | Vectors  |  Complete  |
| 23 | FITS integration testing  |  Complete  |
| 24 | Test with real simulation files  |       Complete|
| 25 | Cleanup |  Complete    |

**Key developments**
- SPH particles in real time
- Comfortably support tens of millions of particles
- Unrestricted number of different components (e.g. stars, gas, dark matter) with an intuitive manager
- Particle size and colour can be controlled by parameters
- Data remains external, no large .blend files required

## Phase 5 — Developer tools and final features

| Stage | Scope | Status |
| --- | --- | --- |
| 26 | Safety limits |  Complete|
| 27 | Blender controls | Complete    |
| 28 | Selection and visibility | Complete |
| 29 | Minor features | In progress |
| 30 | The fun stuff | – |
| 31 | Cleanup | – |

**Key developments**
- A semi-smart project manager. Converted PNG images are stored by default in a central repository with a registry. Existing PNG images are automatically reused if located. The project manager lets users move the images to the project folders or back to the repository, updating the registry so FRELLED knows where to find them.
- A basic error logging functionality and an internal message box to show warnings and errors which are deliberately suppresed in the console
- Renzograms display as single-channel contours in 2D mode (sky projection)
- Colour schemes for maps are now reversible
- Backwards compatible with importing regions from legacy FRELLED
- Angular and physical offsets available for all axes plotting
- Simpler loading options which have sensible defaults for exporting and display. Also provided detailed file encoding precision settings for expert users

Stage 29 : Minor features 
– Could make "Auto import" the preferred button and "Load data" the manual option. Export ranges valuable to have, but rarely actually needed. Check precision levels first though.


Stage 30 : Fun stuff :
– VR button
– Flight sim button with throttle control. Launching collapses all panels; Esc or cancel restores them

Stage 31 : Cleanup
– Documentation ! Check all help files for any changes. Do a complete search of all files in use for "PLACEHOLDER" and "CHECK", I already see some current "PLACEHOLDER" in the tooltips
– Run full regression tests
– Change default central repository location
– Change Jobs location and have it cleaned automatically (unless always likely to be small)
– Check for any other hardcoded folder locations
– Close some Management panels by default
– Remove files in AppData also existing central repository and testing
– Order of operations tests

## Phase 6 — Release
Documentation ! Conver the existing internal help files into readthedocs. Add an index, Blender basics overview, screenshot of FRELLED layout. Add at least some basic walkthroughs. Can we have a link to the documentation in Blender's own Help menu ?
– RECALL : We have a fully worked-out guide for scripted animation already produced, this needs to be included
– Technical documention describing some key low-level stuff. Examples : opacity accumulation (see DISPLAY_HELP_REVIEW.md), non-linear interpolations, supported header data for number of particles, precision of different encoding levels on PNGs (see Phase 29 : Offset Coordinate...  thread). Could have two documents, one aimed at curious users and one at potential developers
– Document syntax of BlenderMask and WCSMask
– Test documentation by uploading to ChatGPT (NOT Codex and asking questions) ?
Choose the simplest installation approach for users on each operating system (INCLUDING MAC). Consider a self-contained Blender distribution with Python dependencies pre-installed, a FRELLED add-on that installs the required modules, and other practical options. Test all features using FITS files from a wide varierty of sources to ensure headers don't cause unexpected loading problems.
Give it a proper license.
Custom splash screen ?
Check phase 1 : benchmarks, colour precision testing
Release in two branches. Developer branch contaiing internal documentation and testing scripts, user branch containing only the essential files and guides


## Final considerations (possibly for a 6.X release)
Perhaps allow loading very large cubes, or quick previews or more standard-sized cubes, using low-resolution PNGs which will consume far less graphical memory. Maybe allow loading a subset at high resolution as a sort of crude AMR.
Support for truly 2D FITS files ?
Any way to show the peak value along the line of sight rather than the sum of values ? Check ChatGPT's previous answers. Maybe not possible in real time, but as a render it might be... give this one to Astra on max, if necessary. 
Split views to show 2D/3D at once, or volume + isosurface or multiple maps/spectra together, for maximum analysis capabilities. Consider what CARTA have done and how people actually use it.
Interoperability with SoFiA but also other packages e.g. DS9.
Fully scriptable ?
Opt-in diagnostic telemetry to assess what users are actually doing.
Auto-optimised marker object positions, based on data density.
Access to observational archives as well as detection/catalogue data; ALMA archive in future should support direct line queries; include NOIRLab and HEASARC for catalogues and ESO/ALMA for observational records
Auto-generated multiple maps with survey images e.g. renzograms + moment map contours etc. One single "multi map" option for common standards with image survey selector. Opens results in a new panel similar to that used for spectra.
Support MW velocity-distance models for region axes, also allow distance for all axes (MW and extragalactic scales may be valid for this).
Allow particles to be occluded by FITS volumes, if possible.
Allow halo particles and sprites.
Have object (not just regions) export/imports button. These will produce lists of objects (regions, annotations, maps), saved to text file. The import will use this so that other FRELLED files can append them. Good for backwards-compatibility and general transfers
Pseduo lazy loading : load low-res textures for a quick preview of large cube, then allow subset selection where can reload data at full res
Investigate a smarter auto-import feature that would better consider distribution of data intensity values, also automatically accounting for encoding. Possibly optimise display along projections with more image planes
Median/mean/peak when using sparse sampling