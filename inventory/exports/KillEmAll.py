# Nuclear script to completely wipe a scene. Unlike earlier version of FRELLED, there is no need to rename the objects before 
# deleting them.
# DO NOT USE THIS SCRIPT UNLESS YOU KNOW WHAT YOU ARE DOING. See also the "RemoveBlanks" script, which only removes the image
# planes. This is safer as there are other objects included in the scene besides the blanks, which it's better not to remove.

# Script executed by : FRELLEDDeveloper.py

import bpy

# Safety catch to prevent the script from being run accidentally !
RunThisScript = False

# Script is normally called from the Developer menu. This includes the same checks, but they're here as well to make it easier
# if we need to run this script independently (just comment out this bit and set RunThisScript to True)
DP = bpy.data.scenes['Blender Data'].develop_props
if DP.remblanks == True and DP.remothers == True and DP.remeveryt == True:
    RunThisScript = True


if RunThisScript == True:

    print('Removing all scene components !')
    # First the textures :
    print('Removing textures...')
    texs = bpy.data.textures
    for tex in texs:
        texs.remove(tex,do_unlink=True)
        
    # Next the materials :
    print('Removing materials...')
    mats = bpy.data.materials
    for mat in mats:
        mats.remove(mat,do_unlink=True)
        
    # Finally the objects
    print('Removing objects...')
    obs = bpy.data.objects
    for ob in obs:
        obs.remove(ob,do_unlink=True)
        
    print('Everybody\'s dead Dave.')