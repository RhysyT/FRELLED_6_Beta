"""Add the authoritative FRELLED graph to a copy of the validated M33 fixture."""
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import types
import zipfile

import bpy

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6/viewer'))
import work_paths

README='''M33 FULL SHADER COMPARISON r1

To start, extract the ZIP, open M33_Shader_Probe.blend in Blender 5.2.1, and
click the triangle "Run Script" button above START_PROBE.py. The main editor
becomes a viewport with the "Probe" sidebar. No terminal or FRELLED install
is needed. All M33 textures and the FRELLED shader graph are packed inside.

THE IMPORTANT COMPARISON IS A VERSUS F
A: Eevee, minimal shader -- the simple scalar greyscale/opacity shader.
F: Eevee, FRELLED shader -- FRELLED's actual production appearance node graph,
   with its live-parameter texture and log decoding/remapping calculations.
C: Direct GPU, minimal shader -- the previous fast texture path, for reference.

A and F use the SAME meshes, slice images, material datablocks, geometry order,
window, view and Eevee settings. Only the connected material-output shader
changes. Unselected shaders remain disconnected from the output. The graph
was built by the current authoritative FRELLED functions and then saved inside
this blend. Its colour/opacity settings are chosen to match the minimal shader.
Optional colour schemes and velocity colouring are disabled, as for greyscale.
This graph retains the normal dynamic controls, not a hand-simplified copy.

The start settings are XY (80 planes), pixel size 1, Eevee samples 1 and maximum
opacity 0.1. To make a comparison, keep view/settings unchanged, switch A/F,
and allow initial shader compilation to settle before judging motion. If A/F
look significantly different, noting that would also be useful. Small manual
rotations are sufficient. "Reset view" restores the same starting framing.

The most useful first test is ZY (300 planes), A versus F at pixel size 1 and
one sample. XY provides a lighter comparison. XZ is optional if the result is
already clear. C can provide a reference after A/F. Brief moderate-zoom trials
and cooling pauses suffice. No deep-zoom or continuous stress test is needed.

If the difference is clear by eye, observations alone are useful. Optional
"Record short sample" makes eight small rotations, discards two warm-ups and
retains six callback times, then restores the view. A sample in A followed by
F at the same settings is useful. Returning to A provides a check for drift.
The waiting interval is excluded, but scheduling, preceding drawing and a GPU
readback are included. Final viewport composition/presentation is excluded.
These are supporting measurements, not FPS. A slow trial can be paused.

"Notes" is shared, and its current value is also copied into each sample when
recording starts. Later edits preserve earlier sample notes. "Save report"
uses a file chooser to export all samples, notes and settings to a new JSON.
Samples are lost when the probe is restarted/closed unless exported.

"Maximum opacity" works in all paths. Pixel sizes 1/2/4 and Eevee samples
1/16/Unlimited remain available. Their selected values persist when switching
method. The primary A/F comparison needs identical values, preferably 1/1.
The checked full-resolution A/F images match closely. At pixel sizes 2 and 4,
the captured A/F images differ visibly for an unresolved reason. For this test,
please keep pixel size 1 so coarse-resolution differences cannot affect it.
Unlimited is FRELLED's current refinement setting. It is not needed initially.
"Pause drawing" hides the volume and stops a short sample.

INTERPRETING THE RESULT
If F becomes much slower than A, the production shader is a substantial cost
even without full FRELLED's other features. If F remains similarly usable,
other features or settings in the full viewer need isolating next. Either
result is useful. It is possible for several costs to contribute together.

This uses M33's full 80/270/300-plane projections with the same 16-bit log
encoding (0.001 to 1) as the preceding texture probe. There is no automatic
projection switching. The volume can be viewed from both sides. This probe
does not add axes, analysis, clipping, regions or export/depth integration.
The full shader is exercised at one matched greyscale configuration, not all
possible FRELLED settings. C still has the previously observed faint-emission
appearance differences and is only a performance reference here.

Normal Blender preferences and FRELLED source are not saved or modified.
The supplied scripts run only when started manually. Opening another blend
removes the controller. External Python source remains authoritative.

Optional Gallifrey launch from the extracted folder:
/home/rhys/Programs/blender-5.2.1-linux-x64/blender --factory-startup --disable-autoexec M33_Shader_Probe.blend --python m33_shader_probe.py
'''


def build():
    parser=argparse.ArgumentParser()
    parser.add_argument('--folder',required=True)
    parser.add_argument('--input',default=str(REPO.parent/'Beta Release Testing/MT1/build2/M33_Texture_Probe.blend'))
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if Path(args.folder).name!=args.folder or args.folder in ('.','..'):raise ValueError('Use a simple new folder name')
    out=work_paths.directory(args.folder)
    target=out/'M33_Shader_Probe.blend'
    if target.exists():raise FileExistsError(target)
    assert len(str(out/'checks/300_-1_F_1_0.1-window.png'))<240
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    source=Path(args.input).resolve()
    input_hash=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=True,use_scripts=False)
    bpy.context.preferences.use_preferences_save=False
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    assert scene['frelled_transparency_probe']=='2.0-m33'
    assert len(scene.objects)==3
    # Import only construction modules under a private package; no viewer registration.
    package=types.ModuleType('probe_shader_source')
    package.__path__=[str(REPO/'FRELLED 6/viewer')]
    sys.modules[package.__name__]=package
    geometry=importlib.import_module('probe_shader_source.geometry')
    shader_transfer=importlib.import_module('probe_shader_source.shader_transfer')
    params=importlib.import_module('probe_shader_source.display_parameters')
    transfer=importlib.import_module('probe_shader_source.transfer')
    props=types.SimpleNamespace(opacity=.1,clip_alpha=0.,contrast=1.,brightness=0.,
        affect_transparency=False,base_colour=(1.,1.,1.),scheme='GREY',
        velocity_enabled=False,velocity_scheme='jet')
    group=geometry.appearance_group('shader-probe',props)
    group.name='FRELLED production appearance'
    group.use_fake_user=True
    shader_transfer.configure(group,dict(low=.001,high=1.,log=True),True,True)
    log_params=transfer.display_parameters(.001,1.,True)
    values=[0,1,0,1,.1,0,1,.5,1,1,1,0,0,0,80,0]+log_params+log_params
    params.update(group,values)
    for image in bpy.data.images:
        if image.get('frelled_owner')=='shader-probe':image.pack()
    for ob in scene.objects:
        uv=ob.data.uv_layers.new(name=geometry.spectral.UV_NAME)
        data=[]
        for loop in ob.data.loops:
            y=ob.data.vertices[loop.vertex_index].co.y
            q=(y+150)/300+(.5/80 if ob['probe_count']==80 else 0)
            data.extend((q,.5))
        uv.data.foreach_set('uv',data)
        ob.data.uv_layers['SliceUV'].active_render=True
        ob.data.uv_layers.active_index=0
        for mat in ob.data.materials:
            nodes,links=mat.node_tree.nodes,mat.node_tree.links
            tex=next(n for n in nodes if n.type=='TEX_IMAGE')
            full=nodes.new('ShaderNodeGroup');full.node_tree=group;full.name='Production appearance'
            links.new(tex.outputs['Color'],full.inputs['Scalar'])
            # Actual spectral input is retained even though velocity colour is disabled.
            geometry.spectral.connect(mat)
            spectral_node=next(n for n in nodes if n.type=='GROUP' and n.node_tree==group)
            # spectral.connect expects the production group; the newly inserted node is it.
            assert spectral_node==full
    source_files={Path(m.__file__).resolve() for name,m in sys.modules.items()
                  if name.startswith('probe_shader_source.') and getattr(m,'__file__',None)}
    source_hashes={str(p.relative_to(REPO)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files}
    scene['shader_source_hashes']=json.dumps(source_hashes,sort_keys=True)
    scene['frelled_transparency_probe']='3.0-shader'
    scene.name='M33 full shader comparison'
    # Retain exact scalar pixels, packed images, meshes and existing minimal materials.
    runtime=REPO/'tools/m33_shader_probe.py'
    text=bpy.data.texts.new(runtime.name);text.write(runtime.read_text(encoding='utf-8'));text.use_module=False
    starter=bpy.data.texts['START_PROBE.py'];starter.clear()
    starter.write('''# M33 FULL SHADER COMPARISON
# To start, click the triangle "Run Script" button above this editor.
# Alternatively, Alt+P with the mouse over this editor runs the probe.
# Compare A (minimal Eevee) with F (FRELLED shader) at unchanged settings.
# The accompanying README.txt describes the short comparison.
import bpy
exec(compile(bpy.data.texts['m33_shader_probe.py'].as_string(),
             'm33_shader_probe.py','exec'),{'__name__':'__main__'})
''');starter.cursor_set(0,character=0)
    scene.eevee.taa_samples=1;scene.render.preview_pixel_size='1'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,check_existing=False)
    (out/'README.txt').write_text(README,encoding='utf-8')
    members=[target,out/'README.txt']
    for name in ('transparency_path_probe.py','m33_texture_probe.py','m33_shader_probe.py'):
        path=out/name;path.write_bytes((REPO/'tools'/name).read_bytes());members.append(path)
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in members}
    (out/'SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with zipfile.ZipFile(out.parent/(args.folder+'.zip'),'x',zipfile.ZIP_DEFLATED) as archive:
        for path in members+[out/'SHA256.json']:archive.write(path,'FRELLED_M33_Shader_r1/'+path.name)
    report=dict(input_blend_sha256=input_hash,source_hashes=source_hashes,
        group_nodes=len(group.nodes),group_links=len(group.links),display_parameters=values,
        slice_materials=650,images=len(bpy.data.images),hashes=manifest)
    (out/'build.json').write_text(json.dumps(report,indent=2)+'\n')
    assert hashlib.sha256(source.read_bytes()).hexdigest()==input_hash
    # Prepare only the asserted isolated GUI profile, before opening the probe.
    bpy.context.preferences.view.show_splash=False
    bpy.ops.wm.save_userpref()
    print('M33_SHADER_BUILT',str(target),flush=True)


if __name__=='__main__':build()
