# Installing FRELLED on Linux
Installing FRELLED is essentially a matter of downloading two files and running three commands.

1) Download the portable Blender installer for [Linux](https://www.blender.org/download/release/Blender5.2/blender-5.2.1-linux-x64.tar.xz/). Even if you already have a copy of Blender somewhere, it's **strongly recommended** to download a separate copy for FRELLED in order to avoid possible dependency conflicts.
2) Unpack Blender somewhere convenient. It doesn't really matter where.
3) Download the Linux-specific FRELLED package **[GIVE LINK]**.
4) Unpack FRELLED somewhere convenient. The Blender directory from step 2 is fine. Open a terminal in that directory.
5) Set the path to the Blender binary using the following command, adjusting the location accordingly :
   - export FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender
6) Run the command to install FRELLED :
   - sh Install_FRELLED.sh
7) Run FRELLED :
     - sh Start_FRELLED.sh

**Caveat :** On some Linux systems you might have to run a one-line version of the above commands :
- FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Install_FRELLED.sh
- FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Start_FRELLED.sh

When you first run FRELLED, Blender will launch and you'll see a popup window asking you to set FRELLED's working directory. This is a necessary one-time setup as it requires a central directory to hold its various working files. Afterwards, just use the Start_FRELLED.sh script to launch FRELLED.

If and when necessary, you'll be prompted to create a project directory to keep analysis files organised (more information can be found in the [project management help file](../help/management-projects.md)). The project directory automatically comes with its own sh script for launching FRELLED in that directory, which doesn't require providing the full FRELLED path as during the installation process.
