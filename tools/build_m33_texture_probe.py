"""Build a self-contained M33 scalar-texture feasibility comparison."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import zipfile

import bpy
import numpy as np
from astropy.io import fits
from PIL import Image
from mathutils import Vector

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6/viewer'))
import work_paths
sys.path.insert(0,str(REPO/'tools'))
import m33_texture_probe as probe

README='''M33 TEXTURE COMPARISON r1

To start, extract this folder, open M33_Texture_Probe.blend in Blender 5.2.1,
and click the triangle "Run Script" button above START_PROBE.py. The viewport
and "Probe" sidebar appear. No FRELLED installation or terminal is needed.

The scene contains real M33 scalar textures packed inside the blend. The
original FITS file is not needed for this display. Its shape is 300 x 270 x 80.
All 650 slices are retained across the three projections. Only the selected
projection is drawn. XY has 80 planes, XZ 270 and ZY 300. There is no automatic
projection switching. All methods support viewing each projection from either
side, with the intended back-to-front slice order updated automatically.

A uses Eevee Material Preview with one scalar PNG and minimal material per
slice. C uses a custom GPU shader with the same scalar values arranged into
a texture atlas, one draw submission per projection, and a Solid viewport.
The atlas has full resolution and retains 16-bit scalar values. This compares
the practical proposed optimised path against a minimal Eevee texture path.
It does not isolate the effect of atlasing from bypassing Eevee.

FIRST TEST
The probe starts with C, XY, pixel size 1, and maximum opacity 0.1.
To compare A and C, keep the window, view and other settings unchanged. After
the initial texture upload/compilation settles, small manual rotations are
enough to judge responsiveness. "Reset view" restores the initial framing.
Then XZ and ZY provide the longer stacks. Full 3D rotation within a fixed
projection can produce the usual slice-stack gaps at edge-on viewing angles.
Choosing another projection restores a more face-on stack.

Brief moderate-zoom tests are enough. "Pause drawing" hides the stack and stops
an active short sample. Cooling pauses are useful on Gallifrey. The probe has
no continuous animation, automatic full sweep, or deep-zoom stress test.

The displayed scalar is a 16-bit logarithmic encoding of the FITS values from
0.001 to 1. Values below the lower bound and invalid voxels display as zero,
and values above the upper bound are clipped to one. This is the retained M33
feasibility display recipe, not a claim to match every current FRELLED default.
Both methods emit greyscale intensity s and use alpha = s x maximum opacity.
No colour or alpha is baked into the textures. "Maximum opacity" changes live
in both paths. Complex FRELLED display transfers and colour schemes are not
implemented here. The original FITS remains untouched.

OPTIONAL SAMPLES AND NOTES
"Record short sample" requests eight small rotations and restores the view.
Two warm-ups are discarded and six drawing-callback times retained. The
method measures scheduling, preceding drawing and a one-pixel readback, and
excludes Blender's final composition/presentation. It is not FPS. Temperature
permitting, one sample per method at the same projection and view is useful.

"Notes" is shared across settings, but THIS M33 PROBE ALSO COPIES THE CURRENT
NOTES INTO EACH SAMPLE when "Record short sample" is pressed. To associate an
observation with a setting, it can be entered before that sample. Later edits
do not change the notes in earlier samples. Unsampled observations can be
appended with labels in the shared Notes field. "Save report" saves all samples
and their notes, plus the current notes/settings, to a new JSON file through a
file chooser. Results remain in memory until exported. Restarting the probe
clears samples. There is no need to save the blend.

LIMITATIONS
This is a standalone rendering feasibility test. It does not implement axes,
WCS, regions, clipping, maps, multivolume integration, ordinary render/export,
or a scientific-analysis interface. The direct drawing ignores other objects'
depth. Its custom volume has no native object selection. All layers are drawn
without depth rejection, backface culling or early opacity termination. A/C
may have small differences from intermediate GPU precision. Pixel sizes 2/4
use different native/custom upscaling paths, so size 1 is the primary test.

Eevee samples starts at 1; Unlimited reproduces FRELLED's current setting.
This control affects A only. The direct path uses an RGBA16F intermediate and
Blender's Standard display conversion, as in the previous uniform probe.
The controller disables preference autosaving for this diagnostic session.
Opening another blend removes its controller and controls. No normal Blender
preferences, FRELLED runtime code or scientific assets are saved or changed.

Optional Gallifrey terminal launch, from this extracted folder:
/home/rhys/Programs/blender-5.2.1-linux-x64/blender --factory-startup --disable-autoexec M33_Texture_Probe.blend --python m33_texture_probe.py
'''


def build():
    parser=argparse.ArgumentParser()
    parser.add_argument('--folder',required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if Path(args.folder).name!=args.folder or args.folder in ('.','..'):
        raise ValueError('Expected a simple new folder name')
    out=work_paths.directory(args.folder)
    target=out/'M33_Texture_Probe.blend'
    if target.exists():raise FileExistsError(target)
    assert len(str(out/'slices/ZY_00299.png'))<240
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    source=REPO.parent/'User Stuff/FITS Files/M33.fits'
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    with fits.open(source,mode='readonly',memmap=True) as hdus:
        raw=np.array(hdus[0].data,dtype=np.float64)
    assert raw.shape==(80,270,300)
    values=np.zeros(raw.shape,dtype=np.float64)
    valid=np.isfinite(raw)&(raw>.001)
    values[valid]=np.clip((np.log10(raw[valid])+3)/3,0,1)
    encoded=np.rint(values*65535).astype(np.uint16)
    del raw,values
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.use_preferences_save=False
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name='M33 real texture comparison'
    scene[probe.MARKER]=probe.VERSION
    scene['fits_sha256']=digest
    scene.render.engine='BLENDER_EEVEE'
    scene.eevee.taa_samples=scene.eevee.taa_render_samples=1
    scene.eevee.use_taa_reprojection=scene.eevee.use_shadows=False
    scene.render.preview_pixel_size='1'
    scene.render.anisotropic_filter='FILTER_0'
    scene.render.dither_intensity=0
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0;scene.view_settings.gamma=1
    world=bpy.data.worlds.new('Black');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(0,0,0,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
    scene.world=world
    slices=out/'slices';slices.mkdir()
    numerical=[]
    for projection,axis in (('XY',0),('XZ',1),('ZY',2)):
        count=encoded.shape[axis]
        # Image pixels use bottom-to-top rows; physical low coordinates are first.
        planes=[np.take(encoded,i,axis=axis) for i in range(count)]
        h,w=planes[0].shape
        cols=10;rows=(count+cols-1)//cols
        atlas=np.zeros((rows*h,cols*w),dtype=np.uint16)
        mesh=bpy.data.meshes.new('A_'+str(count))
        mesh.from_pydata(probe.geometry(count),[],[tuple(range(4*i,4*i+4)) for i in range(count)])
        uv=mesh.uv_layers.new(name='SliceUV')
        uv.data.foreach_set('uv',[c for _ in range(count) for c in (0,0,1,0,1,1,0,1)])
        for i,plane in enumerate(planes):
            path=slices/f'{projection}_{i:05d}.png'
            Image.fromarray(np.flipud(plane).copy()).save(path)
            im=bpy.data.images.load(str(path),check_existing=False)
            im.name=f'{projection}_{i:05d}'
            im.colorspace_settings.name='Non-Color';im.alpha_mode='NONE';im.use_half_precision=False
            im.pack()
            mat=probe.material(im.name)
            mat['m33_slice']=True;mat['slice_index']=i
            nodes,links=mat.node_tree.nodes,mat.node_tree.links
            tex=nodes.new('ShaderNodeTexImage');tex.image=im;tex.interpolation='Closest';tex.extension='CLIP'
            emission=next(n for n in nodes if n.type=='EMISSION')
            mix=next(n for n in nodes if n.type=='MIX_SHADER')
            opacity=nodes.new('ShaderNodeMath');opacity.name='Opacity';opacity.operation='MULTIPLY';opacity.inputs[1].default_value=.1
            links.new(tex.outputs['Color'],emission.inputs['Color'])
            links.new(tex.outputs['Color'],opacity.inputs[0]);links.new(opacity.outputs[0],mix.inputs[0])
            mesh.materials.append(mat);mesh.polygons[i].material_index=i
            atlas[(i//cols)*h:(i//cols+1)*h,(i%cols)*w:(i%cols+1)*w]=plane
        im=bpy.data.images.new('Atlas_'+projection,width=cols*w,height=rows*h,alpha=False,float_buffer=True)
        im.use_fake_user=True  # Custom GPU drawing has no native material user.
        im.colorspace_settings.name='Non-Color';im.use_half_precision=False
        im['columns']=cols;im['rows']=rows
        rgba=np.ones((rows*h,cols*w,4),dtype=np.float32)
        rgba[:,:,:3]=atlas[:,:,None].astype(np.float32)/65535
        im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
        # Verify Blender's loaded PNG scalars agree with atlas scalars, all planes.
        error=0.
        for i,plane in enumerate(planes):
            pixels=np.array(bpy.data.images[f'{projection}_{i:05d}'].pixels[:],dtype=np.float32).reshape(h,w,4)[:,:,0]
            error=max(error,float(np.max(np.abs(pixels-plane/65535))))
        assert error<1e-6,(projection,error)
        numerical.append(dict(projection=projection,count=count,atlas_size=[cols*w,rows*h],maximum_scalar_error=error))
        ob=bpy.data.objects.new('A_'+str(count),mesh);scene.collection.objects.link(ob)
        ob['probe_mode']='A';ob['probe_count']=count
    bpy.context.view_layer.update()
    for ob in scene.objects:ob.hide_set(True);ob.hide_render=True
    for name,path in [('probe_common.py',REPO/'tools/transparency_path_probe.py'),('m33_texture_probe.py',REPO/'tools/m33_texture_probe.py')]:
        text=bpy.data.texts.new(name);text.write(path.read_text(encoding='utf-8'));text.use_module=False
    starter=bpy.data.texts.new('START_PROBE.py')
    starter.write('''# M33 REAL TEXTURE COMPARISON
# To start, click the triangle "Run Script" button in this editor's header.
# Alternatively, Alt+P with the mouse over this editor runs the probe.
# A: Eevee slice images. C: Direct GPU using the same scalar pixels.
# Full instructions are in the accompanying README.txt.
import bpy
exec(compile(bpy.data.texts['m33_texture_probe.py'].as_string(),
             'm33_texture_probe.py','exec'),{'__name__':'__main__'})
''');starter.use_module=False;starter.cursor_set(0,character=0)
    area=next(a for a in bpy.context.window.screen.areas if a.type=='VIEW_3D')
    space=area.spaces.active
    space.shading.type='SOLID';space.shading.light='FLAT'
    space.shading.show_shadows=space.shading.show_cavity=False
    space.shading.use_scene_world=space.shading.use_scene_lights=True
    space.shading.background_type='WORLD'
    for key in ('show_floor','show_axis_x','show_axis_y','show_axis_z','show_cursor','show_extras','show_text'):
        setattr(space.overlay,key,False)
    space.overlay.show_overlays=space.overlay.show_outline_selected=True
    space.show_gizmo=False;space.show_region_ui=True;space.clip_start=.01;space.clip_end=10000
    probe.reset_view()
    area.type='TEXT_EDITOR';area.spaces.active.text=starter
    area.spaces.active.show_word_wrap=True;area.spaces.active.font_size=16;area.spaces.active.top=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,check_existing=False)
    (out/'README.txt').write_text(README,encoding='utf-8')
    members=[target,out/'README.txt']
    for name in ('m33_texture_probe.py','transparency_path_probe.py'):
        path=out/name;path.write_bytes((REPO/'tools'/name).read_bytes());members.append(path)
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in members}
    (out/'SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with zipfile.ZipFile(out.parent/(args.folder+'.zip'),'x',zipfile.ZIP_DEFLATED) as archive:
        for path in members+[out/'SHA256.json']:archive.write(path,'FRELLED_M33_Texture_r1/'+path.name)
    (out/'build.json').write_text(json.dumps(dict(fits_sha256=digest,shape=[80,270,300],numerical=numerical,hashes=manifest),indent=2)+'\n')
    bpy.context.preferences.view.show_splash=False;bpy.ops.wm.save_userpref()
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
    print('M33_TEXTURE_BUILT',str(target),flush=True)


if __name__=='__main__':build()
