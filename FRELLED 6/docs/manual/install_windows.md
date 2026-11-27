# Installing FRELLED on Windows
Installing FRELLED is essentially a matter of downloading two files and running three commands.

1) Download the portable Blender installer for [Windows](https://www.blender.org/download/release/Blender5.2/blender-5.2.1-windows-x64.zip/). Note that you *can* opt to use the regular [.exe or .msi installer](https://download.blender.org/release/Blender5.2/) instead, but this is not currently supported for FRELLED. **The portable version is strongly reccommended,** as this keeps Blender and its Python modules separate from other installations on your system.
2) Unpack Blender somewhere convenient. It doesn't really matter where.
3) Download the Windows-specific FRELLED package **[GIVE LINK]**.
4) Unpack FRELLED somewhere convenient. The Blender directory from step 2 is fine. Open a command prompt or PowerShell in that directory.
5) Depending on whether you prefer the command prompt or a PowerShell terminal, run the following commands (adjust the path appropriately) :
   - Command prompt :
       - set "FRELLED_BLENDER=C:\Path\To\Blender\blender-5.2.1-windows-x64\blender.exe"
   - PowerShell :
       - $env:FRELLED_BLENDER = 'C:\Path\To\Blender\blender-5.2.1-windows-x64\blender.exe'
6) And then in whatever terminal you're running :
   - .\\Install_FRELLED.cmd
   - .\\Start_FRELLED.cmd

When you first run FRELLED, Blender will launch and you'll see a popup window asking you to set FRELLED's working directory. This is a necessary one-time setup as it requires a central directory to hold its various working files. Afterwards, just use the Start_FRELLED.cmd to launch FRELLED.

If and when necessary, you'll be prompted to create a project directory to keep analysis files organised (more information can be found in the [project management help file](../help/management-projects.md)).
