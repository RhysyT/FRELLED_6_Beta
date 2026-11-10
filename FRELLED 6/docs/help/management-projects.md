# Project management

FRELLED can create a lot of ancillary files for viewing and analysis : not only the PNG files required for viewing FITS volumes, but also spectra, figures, external survey images, etc. This requires designating a project folder where all this can be stored. Many operations can proceed without a folder, and FRELLD will only prompt you to designate one when strictly necessary.

Having a folder is, however, highly beneficial for complex projects. Not only does this serves a central location to manage the analysis, but it also allows FRELLED to also store the history of the settings used for each region in generating those maps. Inspecting these stored settings (JSON files) allows you to undo alterations if necessary. 

Note that the image file sets (typically PNG) are managed differently from the other secondary files : images can be shared across multiple locations, while the other files are generally unique to a project and stored only in its own folder. This panel provides some functionality for keeping all of these organised.

## Central image repository

This folder is FRELLED'S primary storage location for all of the PNG FITS volume images. You can use the tools described below to move files between the repository and project folders. For the exact default storage rules, see the final section of this guide.

FRELLED itself maintains a registry so it knows where the files are located, provided you use its internal management tools. When you load a FITS file, it will check both the central repository and project folders for compatible PNG images and use those if suitable, thus avoiding multiple copies of the same files.

Files in the central repository are not all piled in a big ugly heap, but kept organised in subdirectories so they can easily be managed later on.

## Project folder

As well as deciding the location of the central repository, here you can also declare a folder to use for the project. This is highly recommended if you plan on a detailed analysis. Declaring a folder will automatically save the FRELLED.blend file within that folder. Certain operations in FRELLED (e.g. exporting region masks, saving flux results, saving spectral outputs) will also automatically trigger a folder creation window. 

Within the project folder :

- "Assets" contains (optionally) generated images and catalogue tables needed by the project

  
- "Regions" contains region exports and operation histories. Use these to recall previous settings when generating maps and other region-derived outputs


- "Mbspect" contains spectral outputs

Other folders, such as "Animations" and "Movies" might be created by FRELLED or the user for saving animation setup files and rendered outputs.

Keep these folders together with the Blender viewer when copying or moving a project. The original FITS files remain at their selected locations. The PNG images require special treatment, and the tools below describe how to ensure they remain included in a project when you want to change its location.

## Folder inspection

The two "Inspect" buttons let you check the contents of the central repository and the current project to determine which PNG image sets reside there (they don't cover the other project assets). Here you can decide to move the image data sets to the central repository or to the current project folder. The advantage is purely organisational : FRELLED will use the images regardless of where they are, so long as it can find them.

The main advantage of having the images in the project folder is management. With everything the project requires contained in one directory, cleaning up or changing the folder location becomes much easier using external file managers.

FRELLED itself also lets you delete the image data sets here. It will warn you in no uncertain terms if you're planning to delete images which are used across multiple projects.

Note that the project folder also contains a small .txt file describing how to safely dispose of project folders without deleting their image data sets.

## Moving, recovering, and packing data

The main panel also lets you one-click send the current project image data sets to the project folder ("Move to project") or the central repository ("Centralise data"), depending on where they are currently (though it won't let you move images which are in another project folder : for that, you need to open the other project's .blend file). 

Unlike the Inspect tools, this will move all PNG data sets in a project, including those not currently displayed.

"Pack FITS images" packs the image files directly into the FRELLED.blend file (be sure to save the file afterwards for this to take effect). This option is useful for protecting the images against accidental deletion, and also makes the .blend file more portable : if you copy the file to another machine and open it there, the data will still be visible. Note you'll still need to manually include the original FITS file for many operations, as this is not packed into the .blend file. The disadvantage of packing data is that it will make the .blend file significantly larger.

If FRELLED can't locate the required PNG images, i.e. you did a silly thing and deleted them, or manually put them under the sofa, you can use the "Recover missing image sets" button. This gives you two options. You can either open a file browser to locate the files, or regenerate them using their previous export settings.

## Warnings

If you're just using FRELLED for visual inspection, chances are you don't care about any of this. But after a while you might wonder where all the images you created are actually stored. The answer is the central image repository. Every tenth time you open it, FRELLED will check the sizes of the files in the repository and warn you if they exceed a certain value (default 500 MB). You can toggle this on and off here, and adjust the size for the warning in the "Safety limits" panel.

## Wait, I'm confused ! Where do the images go ?

A fair question ! The rules are as follows :

- If you open a fresh FRELLED.blend file and load a brand new data set without doing anything else, they go in the central repository.

- If you then define a project folder, they stay in the repository unless you move them manually.

- If you declare a project folder before loading (brand new) data, new images will be created in that project folder's /Assets/Cubes subdirectory. You can then move them to the repository, if you prefer.

- If you load data, at any time, which has already been generated using the same export settings, FRELLED will consult its registry. If they exist, it will use the appropriate images from either its central repository or another project folder. Thus, images can be shared across multiple projects.

- If you load existing images (i.e. in the central repository or in an existing, separate project folder) and then declare a project folder, FRELLED will automatically prompt you to choose if and where the images should be moved. The other way around (declaring a folder and then loading existing images, if they're in another project) also prompts a movement choice.