# Project management

FRELLED can create a lot of ancilliary files for viewing and analysis : not only the PNG files required for viewing FITS volumes, but also spectra, figures, external survey images, etc. This panel provides some functionality for keeping all of these organised.

## Central image repository

This folder is where FRELLED will hold all of the PNG FITS volume images. You can use the tools described below to move files between the repository and project folders. FRELLED itself maintains a registry so it knows where the files are located (so long as you use its internal management tools). When you load a FITS file, it will check both the central repository and project folders for compatible PNG images and use those if suitable, thus avoiding multiple copies of the same files.

Files in the central repository are not all piled in a big ugly heap, but kept organised in subdirectories so they can easily be managed later on.

## Project folder

As well as deciding the location of the central repository, here you can also declare a folder to use for the project. This is highly recommended if you plan on a detailed analysis. Declaring a folder will automatically save the FRELLED.blend file within that folder. Certain operations in FRELLED (EXAMPLES) will also automatically trigger a folder creation window. If you don't define a folder, all the PNG images will be stored in the central repository.

Within the project folder :

- "Assets" contains (optionally) generated images and catalogue tables needed by the project.
  
- "Regions" contains region exports and operation histories.

- "Mbspect" contains spectral outputs.

Keep these folders together with the Blender viewer when copying or moving a project. The original FITS files remain at their selected locations.

## Folder inspection

The two "Inspect" buttons let you check the contents of the central repostitory and the current project to determine which PNG image sets reside there (they don't cover the other project assets). Here you can decide to move the image data sets to the central repository or to the current project folder. The advantage is purely organisational : FRELLED will use the images regardless of where they are, so long as you can find them.

The main advantage of having the images in the project folder is management. With everything the project requires contained in one directory, cleaning up becomes much easier using external file managers. FRELLED itself also lets you delete the image date sets here. It will warn you in no uncertain terms if you're planning to delete images which are used across multiple projects.

Note that the project folder also contains a small .txt files describing how to safely dispose of project folders without deleting their image data sets.

## Moving, recovering, and packing data

The main panel also lets you one-click send the current project image data sets to the project folder or the central repository, depending on where they are currently.

"Pack data" packs the image files directly into the FRELLED.blend file. This option is useful for protecting the images against accidental deletion, and also makes the .blend file more portable : if you copy the file to another machine and open it there, the data will still be visible. Note you'll still need to provide the original FITS file for many operations. The disadvantage of packing data is that it will make the .blend file signficiantly larger.

If FRELLED can't locate the required PNG images, i.e. you did a silly thing and deleted them, or manually put them under the sofa, you can use the "Recover missing image sets" button. This gives you two options. You can either open a file browser to locate the files, or regenerate them using their previous export settings.

## Warnings

If you're just using FRELLED for visual inspection, chances are you don't care about any of this. But after a while you might wonder where all the images you created are actually stored. The answer is the central image repository. Every tenth time you open it, FRELLED will check the sizes of the files in the repository and warn you if they exceed a certain value (default 500 MB). You can toggle this on and off here, and adjust the size for the warning in the "Safety limits" panel.

## Wait, I'm confused ! Where do the images go ?

A fair question ! The rules are as follows :

- If you open a fresh FRELLED.blend file and load a brand new data set without doing anything else, they go in the central repository.

- If you then define a project folder, they stay in the repository unless you move them manually.

- If you declare a project folder before loading (brand new) data, the images will be created in that project folder's /Assets/Cubes subdirectory. You can then move them to the repository, if you prefer.

- If you load data, at any time, which has already been generated using the same export settings, FRELLED will consult its registry. If they exist, it will use the appropriate images from either its central repository or another project folder. Thus, images can be shared across projects.