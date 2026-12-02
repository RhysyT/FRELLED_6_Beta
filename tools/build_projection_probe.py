"""Build the self-contained, disposable M33 projection demonstration in Blender."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
import numpy as np
from astropy.io import fits

REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'FRELLED 6'),str(REPO/'tools')]
from viewer import work_paths
from viewer.saving import save_project
import projection_probe as probe

OUT=work_paths.directory('M33-projection')
SOURCE=REPO.parent/'User Stuff/FITS Files/M33.fits'
README='''M33 LINE-OF-SIGHT PROJECTION DEMO

To open the demo, use Open_M33_Projection.cmd beside this file. The supplied
Blender 5.2 is used, with trusted scripts enabled for this opening only.
The cube and controller are embedded in M33_Projection.blend.
The companion "projection_session.py" suspends installed FRELLED for this demo
session so its automatic startup cannot replace the demo with its empty layout.
Saved extension preferences are retained for ordinary Blender launches.

The "Projection" sidebar contains all six modes. Normal Blender orbit and zoom
work. "Sky", "Side" and "Oblique" provide repeatable starting views.

This revised demo includes cyan, orange and magenta reference spheres, initially
in front of, inside and behind the cube in the "Sky" view. A green cube and the
3D cursor are outside the volume. To compare depth handling, "Opaque object
occlusion" can be switched off and on. Normal Blender objects can be added.
The original P50 demonstration is left untouched.

With occlusion enabled, each viewing ray ends at the nearest opaque mesh surface.
Only the samples in front of that surface contribute to any of the six modes.
Dark projected pixels allow the native scene to show through. This preserves
the original appearance against black, but is a display convention rather than
a physical opacity assigned to a maximum, mean or median. Cursor/selection and
transparent-object ordering can still differ from an ordinary Blender scene.
Transparent meshes, curves and text do not terminate the ray in Material Preview.

"Black level", "White level" and "Faint detail" adjust contrast. Each mode
remembers its own black and white levels. To reveal weak/noise-dominated maps,
"Fit contrast to view" estimates limits from the central 98 percent of valid
projected values. "Colour scheme" offers greyscale and heat colours.

All modes ignore NaN and infinite input samples, and include finite negative
values. An entirely invalid ray is black. "Apply intensity cutoff" optionally
excludes samples below "Intensity cutoff" from every mode, including the mean
and median denominators. It is off initially. Noise can dominate mean, median
and minimum when all finite values are included.

"Sample every" skips voxel-centre planes along the dominant voxel axis of each
viewing ray. Larger values make sampling sparser. "Viewport pixel size" trades
screen detail for drawing speed. Median makes sixteen additional passes over
each ray and can be noticeably slower. "Pause drawing" suspends the probe.

Maximum/minimum select sample intensities. Mean divides the sample sum by the
valid included sample count. Median averages the two central intensities for
even counts. Sum adds included sampled intensities, without multiplying by
the stride or path length. It is not a calibrated physical integral, and its
brightness depends on direction and sampling. No spectral-unit conversion is
applied at oblique angles. All displayed levels use the FITS intensity values
(summed sample intensity for Sum).

Accumulation composites the same ray samples from front to back, with intensity
setting colour and opacity. "Maximum opacity" controls its opacity per sample.
It is a comparison reference for the familiar accumulated appearance, not an
exact reproduction of production Eevee or its three switching plane stacks.
The same contrast settings are applied per sample in Accumulation, and after
the reduction in the other modes. Lower black levels include negative noise.

This separate experiment uses nearest-voxel samples of a monotonic 16-bit signed
asinh encoding. The entire finite input range is retained. The validity mask is
separate. Reduction is on decoded intensities (never colour or opacity). Median
selects exact code ranks, then averages decoded intensities. This demonstrates
the appearance and arithmetic, not production PNG16 parity or integration.

The probe is viewport-only. Blender F12 and FRELLED figure/animation exports do
not capture it. No production viewer features or saved projects are modified.
'''


def build():
    expected=Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==expected
    bpy.context.preferences.use_preferences_save=False
    bpy.context.preferences.view.show_splash=False
    with fits.open(SOURCE,mode='readonly',memmap=False) as hdus:
        values=np.asarray(hdus[0].data,dtype=np.float32)
    assert values.shape==(80,270,300)
    codes,valid,encoding=probe.encode(values)
    print('PROJECTION_ENCODED',flush=True)
    decoded=probe.decode(codes,encoding)
    error=np.abs(decoded[valid]-values[valid])
    noise=valid & (np.abs(values)<.01)
    buffer=io.BytesIO()
    np.savez_compressed(buffer,codes=codes,valid=valid,encoding=encoding)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene['projection_probe']=True
    scene['source_sha256']=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    scene['projection_ranges']=json.dumps(dict(ACCUMULATION=[0,.3],MAXIMUM=[0,1.5],
        SUM=[0,12],MEAN=[0,.15],MEDIAN=[-.001,.001],MINIMUM=[-.008,0]))
    data=bpy.data.texts.new('PROJECTION_DATA')
    encoded=base64.b64encode(buffer.getvalue()).decode('ascii')
    # Blender Text insertion becomes costly with a multi-megabyte single line.
    data.write('\n'.join(encoded[i:i+120] for i in range(0,len(encoded),120)))
    print('PROJECTION_EMBEDDED',flush=True)
    text=bpy.data.texts.new('projection_probe.py')
    text.write(Path(probe.__file__).read_text(encoding='utf-8'))
    startup=bpy.data.texts.new('PROJECTION_START.py')
    startup.write("import bpy\nexec(compile(bpy.data.texts['projection_probe.py'].as_string(), 'projection_probe.py', 'exec'), {'__name__':'__main__'})\n")
    startup.use_module=True
    bpy.data.texts.new('READ_ME').write(README)
    # A selectable wire reference, without replacing the scientific cube with a mesh.
    bpy.ops.mesh.primitive_cube_add(size=1)
    box=bpy.context.object; box.name='M33 bounds (X, spectral, Y)'
    box.dimensions=(300,300,270); box.display_type='WIRE'; box.show_in_front=True
    box.select_set(False); bpy.context.view_layer.objects.active=None
    examples=bpy.data.collections.new('Occlusion examples (Sky view order)')
    scene.collection.children.link(examples)
    for name,position,colour in [
        ('Front (cyan)',(-65,-215,25),(.02,.8,1,1)),
        ('Inside (orange)',(0,0,0),(1,.22,.02,1)),
        ('Behind (magenta)',(65,215,-25),(.8,.03,.8,1)),
        ('Outside (green)',(-215,0,-55),(.08,1,.2,1))]:
        if name.startswith('Outside'): bpy.ops.mesh.primitive_cube_add(size=40,location=position)
        else: bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=30,location=position)
        ob=bpy.context.object; ob.name=name
        for collection in list(ob.users_collection): collection.objects.unlink(ob)
        examples.objects.link(ob)
        mat=bpy.data.materials.new(name); mat.use_nodes=True
        nodes=mat.node_tree.nodes; nodes.clear()
        emission=nodes.new('ShaderNodeEmission'); emission.inputs['Color'].default_value=colour
        output=nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
        ob.data.materials.append(mat); ob.color=colour; ob.select_set(False)
    bpy.context.view_layer.objects.active=None
    scene.cursor.location=(-210,-170,95)
    light=bpy.data.lights.new('Light for added objects','SUN'); light.energy=2.
    sun=bpy.data.objects.new('Light for added objects',light)
    scene.collection.objects.link(sun); sun.rotation_euler=(1.,0.,.4)
    scene.view_settings.view_transform='Standard'; scene.view_settings.look='None'
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.type='MATERIAL'; space.shading.background_type='WORLD'
            space.shading.use_scene_world=True; space.shading.use_scene_lights=True
            space.overlay.show_floor=False; space.overlay.show_axis_x=False; space.overlay.show_axis_y=False
            space.overlay.show_cursor=True
            space.overlay.show_outline_selected=True
            space.clip_start=.1; space.clip_end=10000
            space.show_region_ui=True
        elif area.type=='PROPERTIES':
            # Keep the main viewport large and the demonstration controls together.
            pass
    scene.world.color=(0,0,0)
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(0,0,0,1)
    probe.start()
    bpy.ops.projection_probe.view(direction='SKY')
    # Same keymap choice as the source viewer, without saving normal preferences.
    preset=Path(bpy.utils.preset_paths('keyconfig')[0])/'Blender_27x.py'
    if preset.exists(): bpy.utils.keyconfig_set(str(preset))
    target=OUT/'M33_Projection.blend'
    assert save_project(str(target),show_save_modified_images_dialog=False)=={'FINISHED'}
    probe.cleanup()
    # The disposable profile alone gets splash-free first-run preferences.
    bpy.ops.wm.save_userpref()
    launcher='\r\n'.join([
        '@echo off','setlocal DisableDelayedExpansion',
        'cd /d "%~dp0"',
        'set "PROJECTION_FILE=%~dp0M33_Projection.blend"',
        'if defined FRELLED_BLENDER (','    set "PROJECTION_BLENDER=%FRELLED_BLENDER%"',
        ') else (',f'    set "PROJECTION_BLENDER={bpy.app.binary_path}"',')',
        'if not exist "%PROJECTION_BLENDER%" goto missing',
        'if not exist "%PROJECTION_FILE%" goto missing',
        'if not exist "%~dp0projection_session.py" goto missing',
        'start "M33 projection demo" "%PROJECTION_BLENDER%" --enable-autoexec --python "%~dp0projection_session.py" "%PROJECTION_FILE%" %*',
        'exit /b %errorlevel%',':missing',
        'echo Could not find Blender, the demonstration file or projection_session.py.',
        'echo Blender: "%PROJECTION_BLENDER%"','echo Demo: "%PROJECTION_FILE%"','pause','exit /b 1',''])
    (OUT/'Open_M33_Projection.cmd').write_bytes(launcher.encode('utf-8'))
    (OUT/'projection_session.py').write_bytes((REPO/'tools/projection_session.py').read_bytes())
    (OUT/'README.txt').write_text(README,encoding='utf-8')
    report=dict(blend=str(target),source_sha256=scene['source_sha256'],shape=list(values.shape),
        finite=int(valid.sum()),invalid=int((~valid).sum()),encoding=list(encoding),
        maximum_encoding_error=float(error.max()),noise_maximum_encoding_error=float(np.abs(decoded[noise]-values[noise]).max()),
        longest_output_path=max(len(str(OUT/name)) for name in ('M33_Projection.blend','Open_M33_Projection.cmd','build.json')))
    (OUT/'build.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('PROJECTION_BUILT '+json.dumps(report),flush=True)


if __name__=='__main__': build()
