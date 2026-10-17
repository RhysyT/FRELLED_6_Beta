import bpy,gpu
print('FROM_IMAGE',gpu.texture.from_image.__doc__)
print('GL_LOAD',bpy.types.Image.bl_rna.functions['gl_load'].description)
print('GPU_OFFSCREEN',gpu.types.GPUOffScreen.draw_view3d.__doc__)
