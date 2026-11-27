# A User's Guide to FRELLED
![image](FRELLEDLogo_SplashScreen_Final.png)
FRELLED is suite of astronomical data visualisation tools developed for [Blender](https://www.blender.org). It allows real time display of 3D volumetric data cubes, supports n-body and SPH particle display, isosurfaces, contour plots, moment maps, spectral analysis tools, and lots of other things. It's especially geared towards visual source extraction and analysis in data cubes.

You can find a more complete list of FRELLED's features and a gallery [here](./feature_list.md) It's designed to be user-friendly with a GUI for everything, but is also scriptable. 

## System requirements
Hardware : The ideal is a gaming rig with as much GPU power as possible. The development machine was a Lenovo Legion 5 with an NVIDIA RTX 2060. Other shared graphics cards should work, though much older ones (e.g. NVIDIA GTX 640) may give less impressive results. That said, even shared graphics should give usable results for 2D mode. As a best guess, see [Blender's requirements page](https://www.blender.org/download/requirements/).
Software : None, really. FRELLED installs its own standalone dependencies. If you can run Blender 5.2.1 (see below), you're probably good to go.
- Caveat : Windows 11's dastardly "Smart App" security garbage may block FRELLED from installing. It **should** now be possible to simply disable this and re-enable it afterwards though.

## Installation
**FRELLED is currently in a limited beta release stage** (please do not reshare this until initial testing confirms there are no major issues remaining). For this reason, installation is marginally more complicated than the intended final release, but should still be a straightforward matter of download, unpack, and then copy and paste three commands.
- [Windows guide](install_windows.md)  
- [Linux guide](install_linux.md)  
- [Mac guide](install_mac.md) **\[PLACEHOLDER\].**
  
Operations of FRELLED are near-identical across all operating systems. The only marginal difference is how you run the code post-installation.

## Running FRELLED after the initial setup
The above installation guides include how to run FRELLED for the first time. Running FRELLED subsequently is just a matter of re-running the final command, i.e. :
- Windows : `Start_FRELLED.cmd`
- Linux : `sh Start_FRELLED.sh`

One small exception. Note that when you save a FRELLED project or .blend file, a separate launcher command is generated within that project folder. You can either launch FRELLED using the standard launcher and then open the corresponding .blend file, or run the project-specific launcher instead. More on projects can be found in the [how-to guides](project-management-basics.md) and in the [reference help file](../help/management-projects.md).

## Getting Started
The standard FRELLED interface is shown below :
![image](FRELLEDInterface.png)
Note that FRELLED is essentially a _total conversion mod_ for Blender. The standard interface has been reconfigured to make it astronomer-friendly, but if you're a regular Blender user this may look a bit confusing.

Some essential points :
- Standard Blender controls : Use the **File menu** to save and re-open your FRELLED files. These hold essentially everything you see within Blender, not just the FITS images, but everything else you'll set up as well.
- File controls : Use the file browser here to load a FITS file from disk.
- 3D viewport : This is where the FITS file data will be shown. Here you can navigate in and around your data and create objects to analyse it.
- Display controls : Here you can set how the data is displayed, varying the data value range and altering the colour scheme. These controls update in real time.
- Other control tabs : Click these to reveal additional FRELLED functionality. If you just want to look at data, you don't need to worry about these.
- Collapsed panels : Panels which are collapsed by default have generally somewhat more advanced features. Click their ">" symbols on their left to expand them.
- Navigation controls : Allows you to navigate using world coordinates and pixel coordinates.
- 3D cursor : Place this with the **left mouse button**. Useful for navigation and adding objects for analysis.
- Timeline : Most useful in **2D mode** (and when configuring an animation), where it shows which slice of the data is currently visible. Click (and drag) within the timeline area to change the visible data slice.

### [The basics of Blender](blender-basics.md)
This guide describes how to navigate in 3D, how to control the various panels and tabs, and the importance of saving your .blend files.
If you prefer to learn by doing something practical, the following illustrated guides have got you covered. They are by no means complete, but intended to provide easy walkthroughs of some of the most common tasks and are aimed at beginners. More details can be found in the reference guides given below, which are also available directly within FRELLED via the help icons.

### [How do I just quickly display a FITS file ?](fits-step-by-step.md)
This guide walks you through the basics of loading a FITS file and navigating within it.

### [What should I do if the performance sucks ?](improve-performance.md)
Some tips and tricks on improving the display, particularly useful on lower-end systems or if Blender just hates you for some reason.

### [What if I want to do a lengthy analysis of a file ?](project-management-basics.md)
This guide demonstrates the basics of setting up a project folder and long-term file management.

### [How do I visually catalogue sources ?](visual-source-finding.md)
Worked example of how to go about doing visual source extraction using FRELLED, one of its main purposes.

### [How can I overlay SoFiA catalogues ?](show-me-sofia.md)
Prefer to find your sources algorithmically, but still want to check them visually ? No problem ! Here's how to load a pre-generated mask file from SoFiA, as well as how to load in generic catalogues from other offline files.

### [How can I make a pretty picture to impress people ?](fly-my-pretties.md)
Once you've analysed the data and discovered something worth reporting, here's how you can save a nice shiny figure you can use to convince everyone you're a genius.

## Reference Guides
The following documents are also available directly within FRELLED via the "?" help icons in every panel. They are more detailed than the above guides, but are generally more useful as reference than hands-on instructions.

### Permanent controls
Actually, you can dismiss and summon the main group of tabs with the T key. The other two panels can be toggled with the N key, so they're not really permanent, but I didn't know what else to call them.
- [Coordinate configuration](../help/analysis-coordinates.md) : Change the celestial and spectral coordinates of the axes
- [Navigation](../help/analysis-navigation.md) : Show and set the world and pixel coordinates, and also change the view

### FITS Display tab
- [Main data controls](../help/display-main.md) : Controls selecting and viewing the main file
- [Particle display](../help/display-particles.md) : Loads n-body and SPH particles 
- [Multi-volume display](../help/display-volumes.md) : Allows loading additional FITS volumes
- [Display controls](../help/display-controls.md) : Adjusts the display parameters for loaded FITS data
- [Advanced import options](../help/display-import.md) : More precise control over how FRELLED imports the data, for optimising the display
- [Advanced display controls](../help/display-advanced.md) : A few additional controls over the display, which are nice to have but not really necessary
- [Velocity colour map](../help/display-velocity.md) : Lets you replace the colours with a colour map based on the spectral axis
- [Heightfield display](../help/display-heightfields.md) : For converting a 2D slice into a 2.5D displacement map

### FITS Analysis tab
- [Files](../help/analysis-files.md) : Specify the FITS file to analyse instead of displaying
- [Region setup](../help/analysis-regions.md) : Create region objects to mask and analyse data
- [Region mapping](../help/analysis-mapping.md) : Create maps within regions (flux, contours, etc.)
- [Query external databases](../help/analysis-queries.md) : Use regions to query online databases and overlay marker objects
    - [Advanced queries – Getting Started](../help/advanced-query-getting-started.md) : Explains the workflow for more advanced queries
    - [Advanced queries – Catalogue](../help/advanced-query-catalogue.md) : How to choose an arbitrary catalogue from VizieR and other services
    - [Advanced queries – Conditions](../help/advanced-query-conditions.md) : How to set filters for the advanced queries
    - [Advanced queries – Results](../help/advanced-query-results.md) : Explains the results of the advanced query
- [FITS operations](../help/analysis-fits.md) : Process the FITS file to apply masking or extract cubelets
- [Spectral analysis](../help/analysis-spectra.md) : Mbspect-like spectral analysis tool

### FITS Figures tab
- [Main display options](../help/figures-main.md) : Configure the display for screen or print
- [Region annotations](../help/figures-annotations.md) : Add labels and symbols to regions
- [Region/figure management](../help/figures-regions.md) : Control region visibility
- [Figure setup](../help/figures-image.md) : Set up region viewing for optimised figures
- [Advanced camera/animation control](../help/figures-animation.md) : Create turntable animations
- [Animate ALL THE THINGS!](../help/figures-display-animation.md) : Animate every parameter in FRELLED (nearly)

### FITS Management tab
- [Project management](../help/management-projects.md) : Manage the files FRELLED creates
- [I Should Be Working](../help/management-recreation.md) : Enter virtual reality and a flight sim mode !
- [Safety limits](../help/management-safety-limits.md) : Adjust warning levels for memory limits
- [Survey mirrors](../help/management-survey-mirrors.md) : Control which mirrors are checked for online surveys
- [Encoding and performance controls](../help/management-encoding.md) : Optimise the data and display for performance or quality
- [Blender controls](../help/management-blender.md) : Show diagnostic info and enables error logging
- [Visibility and selection](../help/management-components.md) : Control the visibility and selectability of individual components

## Technical Information
Two additional, longer guides are provided which go into a couple of more niche areas in considerably more depth :
- [How to animate everything, in detail](../guides/ANIMATION_DISPLAY_FILES.md) : A much fuller guide than the help files, explaining how to create animations in FRELLED using external scripts
- [Converting HDF5 particle files to FITS](../guides/HDF5_PARTICLE_CONVERSION.md) : Guide which includes some basic scripts to convert HDF5 particle files to FRELLED-compatible FITS tables

In addition, the following documents give more details on some of the behind-the-scenes operations. Note that **these are AI-generated** and will be humanifed in a future release :
- [How the launcher configures Blender](technical-launcher.md)
- [How Blender finds the FRELLED scripts](technical-scripts.md)
- [Opacity accumulation](technical-opacity.md)
- [Encoding precision levels](technical-encoding.md)
- [Mask file syntax](technical-mask-files.md) 
- [Eevee lookup shader details](technical-eevee-lookup.md)

## License and Acknowledgement
FRELLED will get whatever license Blender requires to make it an official extension.
I'd like to thank absolutely everybody even though nobody did anything.

## AI Declaration
AI is wonderful ! All hail our glorious new masters ! I am writing this entirely of my own free will !

Maintaining FRELLED as a solo developer was proving impossible, let alone keeping up with Blender developments. The arrival of generative AI has changed all that. Whereas FRELLED 5 took years to redevelop from the previous versions, version 6 was recoded in and expanded in a few months. FRELLED 6 is based on Blender 5.2.1+, developed using ChatGPT 6 "Astra" and 6.1 "Sol" using Codex. It is entirely vibe-coded/refactored, based on providing Codex with a reference copy of FRELLED 5 and extensive descriptions of the intended UX. 

While Codex provides and runs its own deterministic tests, every feature has also been human tested and approved. Documentation is almost entirely human authored because Codex can't write for toffee (sorry Codex but it's true). Exceptions include the technical documentation listed above, a very few parts of some of the first help files produced, and a couple of the animation and HDF5 conversion guides.