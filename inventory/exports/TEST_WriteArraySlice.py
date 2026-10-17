# For testing purposes, write a 2D array to a file. Useful for testing if image generation is working correctly. Not called 
# anywhere in released versions of the code

def writeslice(inputarray):
    arrx = inputarray.shape[1]
    arry = inputarray.shape[0]
    
    arrfile = open('TestSlice.txt','w')
    for i in range(arrx):
        for j in range(arry):
            arrfile.write(str(i)+' '+str(j)+' '+str(inputarray[j,i])+'\n')
    
    arrfile.close()