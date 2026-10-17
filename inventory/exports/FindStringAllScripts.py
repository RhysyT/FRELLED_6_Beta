# Searches all built-in scripts for a string, returning the name of all scripts where the string is found. This can be more
# convenient than using the GUI with the "All" toggle, because that forces the user to repeatedly press "Find Next" when it
# reaches the end of a script.

# Standalone script not called by any of the others. Must be run manually.

import bpy

string_to_find = 'UnfriendlyBananas'

stringfound = False

print('Searching for string :',string_to_find,'...') 

for textfile in bpy.data.texts:
	textstring = textfile.as_string()
	# Print the name of the script containing the string, except for this one
	if string_to_find in textstring and textfile.name != 'FindStringAllScripts.py':
		print('String found in',textfile.name)
		stringfound = True
		
if stringfound == False:
	print('Not found anywhere ! Search does not inlcude script names. Rememeber if scrips are imported as functions, the .py extension is omitted.')