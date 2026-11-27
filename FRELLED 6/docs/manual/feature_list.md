# Overview Of FRELLED's Main Features
FRELLED was designed primarily to allow visual inspection of 3D volumetric FITS files because that sounded like a cool thing to do. It was also built with visual source finding as a core feature. Over the years, this feature list has expanded considerably, and the best way to explain this is with a bunch of pretty pictures.

## Feature Gallery
**Volumetric data display** in the main FRELLED interface, here showing data from the [VLA Galactic Plane Survey](https://cade.irap.omp.eu/doku.php?id=vgps). See the [quick start guide](fits-step-by-step.md) on loading data.
![VLAGPS data shown in the standard volumetric view.](VLAGPS.png "VLAGPS data shown in the standard volumetric view.")

**Isosurfaces**. This example uses the supplied M33 HI data cube from [AGES](https://web.archive.org/web/20200706191207/http://www.naic.edu/~ages/), showing [isosurfaces](../help/![Isosurfaces](M33VolumeIso.png "Isosurfaces") and the standard volumetric data display on the right.
![M33 shown using isosurfaces (left) and volumetrics (right).](M33VolumeIso.png)

**Heightfields, a.k.a. displacement maps.** Another view of M33, this time showing a 2D slice thorough the data with intensity causing [orthogonal displacement](../help/display-heightfields.md). Of course, you can also show regular channel maps and P–V diagrams _without_ displacement.
![M33 shown as a heightfield, where the data is displaced at according to the data value at each pixel.](M33Heights.png)

**SPH particles in real time.** Whereas FRELLED 4 could show a few tens of thousands of particles in real time, and SPH particles in a rendered view, FRELLED 5 easily handles tens of millions of SPH [particles in real time](../help/display-particles.md). These examples show a cosmological simulation from [GADGET](https://yt-project.org/doc/cookbook/yt_gadget_analysis.html) using 1 million SPH particles
_Large-scale view :_
![GADGET SPH particles shown on a cosmological scale.](ParticlesLSS2.png)
_Close-up view of the same data using a different colour scheme :_
![Close-up view of the same GADGET simulation, using a different colour scheme.](ParticlesClose.png)

**Visual cataloguing tools.** Interactively create [regions](../help/analysis-regions.md) to mask and analyse data. Regions can be used to just retrieve the coordinates of an object for for generating various maps and spectra (see below). They can appear as solid colours or wireframe outlines and retrieved by name. This example uses an [AGES](https://web.archive.org/web/20200706191207/http://www.naic.edu/~ages/) data set.
![Sources found in an AGES data cube. Here cuboid regions of different colours and display style are used to hide and inspect particular targets.](VC1Sources.png)

**Spectral analysis.** Refactored from MIRIAD's _mbspect_ task, FRELLED provides its own standalone spectral analysis tool. Find the sources in the 3D viewport, set a few extra parameters, _et voilà_, an interactive, customisable spectrum with useful diagnostic parameters included. All measured values and the spectrum itself are stored in ASCII files.
![Example HI spectrum showing the interactive window.](FRELLEDSpectrum.png)

**Maps and figures.** Composite example showing various [mapping types](../help/analysis-mapping.md) possible in FRELLED, with different region axes settings, shown as they appear in the 3D viewport. These can be further annotated using the [annotations panel]((../help/figures-annotations.md).
![Example maps created directly in the 3D viewport.](VC1Maps.png "Example maps created directly in the 3D viewport.")

**External surveys.** As well as loading in objects found in external databases into FRELLED, you can also run NED, SIMBAD, VizieR and other queries to generate interactive HTML tables. The columns can be configured within FRELLED, and you can change the coordinate conventions on the fly,
![Example query table, in this case using VizieR to retrieve data from the ALFALFA catalogue.](TableExample.png)


## What's New In FRELLED 6
The main previous releases were [version 4](https://frelled.fandom.com/wiki/FRELLED_Wikia) and [version 5](https://frelled.wikidot.com/start), while a full archive of all releases can be found on the [FRELLED home page](http://www.rhysy.net/Code/Software/FRELLED/). Older versions, 1–4, were mainly incremental, internal development releases using Blender 2.49, while version 5 involved a complete recoding over the entire Python code to bring FRELLED into Blender 2.79. 

The following lists the main changes and developments compared to version 5.

### Performance and basic visualisation
- On compatible systems, substantially better performance. No need for sparse sampling even on large (~1000^3^ voxels) cubes. Faster loading, greater FPS, and no intrinsic limit on the maximum size of the data allowed.
- Data display range can be adjusted in real time with no need to re-export the data. This removes the principal disadvantage of FRELLED compared to standard viewers. Also supports more ways to control the data display for extremely powerful control over how the data is shown on the screen.
- A simpler "Load data" button now handles all the basic settings for you, with no need to fine-tune the parameters ahead of time since they can be adjusted afterwards anyway. For some cases, choosing the export settings is still valuable, and these features are still included, just less necessary.
- You can switch between 2D and 3D without re-exporting the data. Separate images can still be used if needed.
- Isosurfaces generate much faster and now no longer have horrible visual artifacts in the real time display.
- Particles are back ! A long-lost feature from FRELLED 4, now greatly expanded. Displaying tens of millions of SPH/n-body particles (and vectors) in the real time display is now possible.
- Regions can be used to restrict the display of the FITS volume to a limited section of the data.

### Data management
- No more need to manually copy the whole FRELLED suite every time you view a data cube. Instead, FRELLED 6 uses a projects->assets structure. A centralised repository holds all the exported images and a registry manages where they're all stored. If you request loading a cube that's already been exported with the same settings, FRELLED will use that existing data instead of creating yet more files.
- All scripts are now in external files. This means that updating one will update them in all FRELLED instances using your installation, though you can't access them directly within FRELLED any more. Creating a fully independent version of FRELLED is still possible if you copy all the Blender and FRELLED files to new directories.
- Project folders store all external images and anything else the software requires. If you just want to a view a cube, you won't notice anything, but if a project folder is necessary, the software will prompt you to create one. It will also periodically warn you if the central image repository gets above a threshold disk space (default 500 MB).

### External data and queries
- More external survey images can be loaded directly into FRELLED : Legacy Survey, GALEX, Pan-STARRS, SDSS, DSS2 and 2MASS are all supported (including individual bands), as are custom HiPS. Backup mirrors are used in the event of downtime.
- The "Resolve source" tool now supports retrieving the redshift as well as the sky coordinates of a source.
- Querying external databases can now produce marker objects directly within the viewer, showing the location of known objects. The main panel supports NED and SIMBAD queries directly, while the Advanced panel allows for a few other presets (e.g. RC3, HIPASS, 2MASS) plus arbitrary queries through VizieR.
- External queries return interactive HTML tables with direct links to survey results.
- Direct support for loading the mask files produced by SoFiA is included, allowing automatic results to be overlaid for visual inspection.

### Analysis tools
- Mbspect-style spectral analysis tool included directly in the code with no need to install MIRIAD. Provides more robust position checking and an interactive GUI for plotting the spectra.
- Peak/integrated flux maps, velocity/dispersion maps, as well as external survey images, can all be displayed with adjustable transparency to make them easy to overlay. Maps are also generated massively faster than in FRELLED 5, with adjustable colour schemes and data ranges that don't require regeneration.
- Regions can be used to generate masked FITS files and extract cubelets directly from within FRELLED, with no need for MIRIAD.
- Coordinates in the Navigation panel can (optionally) update automatically with the 3D cursor.
- Region files now store the object type and rotation when exported
- A full FITS header editor is included for those problematic files that give weird results.