# Installing FRELLED
The procedure is identical on all operating systems, with the only difference being which files you have to download.

## Installation
1) Download Blender for either [Windows](https://www.blender.org/download/release/Blender5.2/blender-5.2.1-windows-x64.zip/) or [Linux](https://www.blender.org/download/release/Blender5.2/blender-5.2.1-linux-x64.tar.xz/) using those links, then unpack the files somewhere where you're happy Blender can live. You can then delete the downloaded archive file.
2) Download the FRELLED extension for either [Windows](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/frelled-6.0.0-beta.20261201.2-windows-x64.zip) or [Linux](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/frelled-6.0.0-beta.20261201.2-linux-x64.zip) and put it anywhere. Do **NOT** unpack this file !
3) Open Blender. This is just like running any other executable or binary : e.g. double-click "blender.exe" on Windows (or run ./blender.exe from a terminal), or run ./blender from Linux, while in the appropriate directory.
4) Open Blender's Edit → Preferences menu.
  ![image](Installation-1.png)
5) Go to "Get extensions" and use the small down arrow in the upper right to choose "Install from disk". Use the menu that opens to locate the FRELLED extension (a ZIP file) that you downloaded in step 2 and press "Install from disk". FRELLED will immediately install and activate.
  ![image](Installation-2.png)
6) FRELLED will raise a small pop-up window asking you to specify a folder where it can place files essential for its operations. Choose a location you can easily access.
7) Optionally, download an [example FITS file of M33](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/M33.fits). This is a useful sanity-check file to [load for display in FRELLED](fits-step-by-step.md) and ensure everything is working as expected. 

Notes : FRELLED has been developed and tested in Blender 5.2.1. It also installs and appears basically functional on Blender 5.3.0, but not extensively tested on that version.

## Managing the installation
Once installed, FRELLED reconfigures Blender permanently : every time you launch Blender (step 3 above), you'll get FRELLED instead. You can now move or delete the FRELLED extension ZIP file and it won't affect the installation.

To disable FRELLED without uninstalling it, go to Edit  → Preferences → Add-ons (underneath "Get extensions") and use the checkbox to deactivate or re-active the FRELLED extension. Note that after deactivating it, you may need to close Blender and re-open to fully restore its default appearance. You can toggle activation/deactivation at any time.

## Uninstalling FRELLED
To fully uninstall FRELLED, go to "Get extensions", find the FRELLED extension, and use the little down arrow to select "Uninstall". This will not remove the working directory you created in step 6 above, or any of the [project folders](project-management-basics.md) you create while using FRELLED.

![image](Installation-3.png)

## Gotchas
While FRELLED installs its own dependencies, and these _should_ play nicely with any others installed, there's a possibility that if you install other Blender extensions, they might not. The best way to avoid this is to use the self-contained installation directory for Blender as given in the above guide. This will keep this version of Blender essentially separate from any other versions you might have installed on your system.