# Goes through all scripts and finds where they're called or imported in other scripts. 

# Standalone script not called by any of the others. Must be run manually.

import bpy

# First get the name of each script in the file
scriptnames = []
for textfile in bpy.data.texts:
    if '.py' in textfile.name:
        scriptnames.append(textfile.name)
        
# Now go through each script looking for the string needed to execute every other script
print('Checking for direction execution of scripts...')
print('')
for textfile in bpy.data.texts:
    # Convert the script into a simple string we can search
    textstring = textfile.as_string()
    
    somethingfound = False
    
    for scriptname in scriptnames:
        # Two different ways to execute a script. The first is complete. The second is part of a process, but this is the key
        # way to identify each individual script run in this way
        scriptexecutestring = 'exec(bpy.data.texts[\''+scriptname+'\'].as_string())'
        scriptrunstring = 'text = bpy.data.texts[\''+scriptname+'\']'
        
        if scriptexecutestring in textstring:
            print(scriptname,'is executed by the standard method in the script :',textfile.name)
            print('')
        
        if scriptrunstring in textstring:
            print(scriptname,'is executed by the secondary method in the script :',textfile.name)  
            print('')

print('')
print('')        
        
print('Checking for scripts imported as functions...')
print('')
for textfile in bpy.data.texts:
    # Convert the script into a simple string we can search
    textstring = textfile.as_string()
    
    for scriptname in scriptnames:   
        scriptshortname = scriptname.split('.py')[0]
        if 'import '+scriptshortname in textstring:
            print(scriptname,'is imported as a function in',textfile.name)
            print('')
            
print('Done !')