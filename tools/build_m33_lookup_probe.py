"""Build the finite-scalar transfer lookup experiment from the checked fixture."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import zipfile

import bpy
import numpy as np

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6/viewer'))
import work_paths

README='''M33 TRANSFER LOOKUP PROTOTYPE r1

To start, extract the ZIP, open M33_Lookup_Probe.blend in Blender 5.2.1 and
click the triangle "Run Script" button above START_PROBE.py. The viewport
opens with the "Probe" sidebar. No FRELLED installation or terminal is needed.

F: Eevee, FRELLED shader -- the existing production appearance graph.
L: Eevee, lookup shader -- a colour/opacity table calculated when settings change.
Both methods use the same slice images, geometry, view, display settings and
Eevee engine. Pixel size and Eevee samples are fixed at 1 for this comparison.

The lookup enumerates all 65,536 possible PNG16 scalar values. It does not
reduce the scalar resolution. This remains an experiment for single-component
PNG16 display. Floating-point image formats, velocity colouring, independent
colour components and full viewer integration are outside this prototype.

FIRST COMPARISON
At ZY (300 planes), keep the view unchanged and compare F -> L -> F after the
initial shader compilation/texture upload settles. Small manual rotations are
enough. Does L feel more like the earlier minimal shader? Are there unexpected
colour/opacity differences? XY provides a lighter comparison if useful.
Brief moderate-zoom trials and cooling pauses suffice. No deep-zoom or long
stress test is needed. "Pause drawing" hides the data and stops a short sample.

SECOND COMPARISON
The "Maximum opacity" slider and display presets update both methods. Presets
exercise logarithmic/linear display, reversed ranges, separate colour/opacity
ranges, brightness/contrast, an opacity cutoff, and colour schemes. The expected
view changes between presets, but should agree between F/L for each preset.
Does dragging opacity remain responsive with L? It is useful to check whether
the speed advantage survives in colour and the reversed/range-limited cases.
There is no need to record a complete matrix of all presets/projections.

"Last table calculation" is CPU time for computing the latest table. The report
also records assigning the image data and updating the reference shader. Those
CPU measurements exclude deferred GPU upload and final display. Slider feel is
therefore still an important observation. Tables are only recalculated after
display settings change, not while orbiting or switching F/L.

OPTIONAL SAMPLES AND NOTES
"Record short sample" requests eight small rotations, keeps six after two
warm-ups, then restores the view. One sample in each method at the same view
is useful. Times include event scheduling, preceding drawing and a synchronous
one-pixel readback, but exclude final composition/presentation. They are not FPS.
The current Notes text is copied into each sample when it starts. Later edits
preserve earlier sample notes. "Save report" exports all samples, their notes,
the latest shared notes/settings and table-update CPU timings to a new JSON.
Samples remain in memory only until exported or the probe is restarted/closed.

All M33 images, lookup/palette images and reference graphs are packed. Normal
Blender preferences, FRELLED runtime code and scientific input are not saved
or modified. The controller is removed when another blend is opened. This
standalone prototype has no axes, analysis or production export integration.

Optional Gallifrey command from the extracted folder:
/home/rhys/Programs/blender-5.2.1-linux-x64/blender --factory-startup --disable-autoexec M33_Lookup_Probe.blend --python m33_lookup_probe.py
'''


def helper_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def lookup_group(image):
    group=bpy.data.node_groups.new('FRELLED lookup appearance','ShaderNodeTree')
    group.interface.new_socket(name='Scalar',in_out='INPUT',socket_type='NodeSocketFloat')
    group.interface.new_socket(name='Shader',in_out='OUTPUT',socket_type='NodeSocketShader')
    nodes,links=group.nodes,group.links
    inp=nodes.new('NodeGroupInput');out=nodes.new('NodeGroupOutput')
    def op(kind,*args):
        n=nodes.new('ShaderNodeMath');n.operation=kind
        for i,value in enumerate(args):
            if isinstance(value,(float,int)):n.inputs[i].default_value=value
            else:links.new(value,n.inputs[i])
        return n.outputs[0]
    index=op('FLOOR',op('ADD',op('MULTIPLY',inp.outputs['Scalar'],65535),.5))
    x=op('DIVIDE',op('ADD',op('MODULO',index,256),.5),256)
    y=op('DIVIDE',op('ADD',op('FLOOR',op('DIVIDE',index,256)),.5),256)
    uv=nodes.new('ShaderNodeCombineXYZ');links.new(x,uv.inputs['X']);links.new(y,uv.inputs['Y'])
    tex=nodes.new('ShaderNodeTexImage');tex.name='Transfer lookup';tex.image=image
    tex.interpolation='Closest';tex.extension='EXTEND';links.new(uv.outputs[0],tex.inputs['Vector'])
    emission=nodes.new('ShaderNodeEmission');links.new(tex.outputs['Color'],emission.inputs['Color'])
    transparent=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader')
    links.new(tex.outputs['Alpha'],mix.inputs[0]);links.new(transparent.outputs[0],mix.inputs[1])
    links.new(emission.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],out.inputs['Shader'])
    group.use_fake_user=True
    return group


def build():
    parser=argparse.ArgumentParser();parser.add_argument('--folder',required=True)
    parser.add_argument('--input',default=str(REPO.parent/'Beta Release Testing/MS1/build1/M33_Shader_Probe.blend'))
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if Path(args.folder).name!=args.folder or args.folder in ('.','..'):raise ValueError('Expected a new simple folder name')
    out=work_paths.directory(args.folder);target=out/'M33_Lookup_Probe.blend'
    if target.exists():raise FileExistsError(target)
    assert len(str(out/'checks/300_-1_L_neutral.png'))<240
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    source=Path(args.input);input_hash=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=True,use_scripts=False)
    bpy.context.preferences.use_preferences_save=False;bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene;assert scene['frelled_transparency_probe']=='3.0-shader'
    transfer=helper_module('lookup_transfer_reference',REPO/'FRELLED 6/viewer/transfer.py')
    palettes=helper_module('lookup_palette_reference',REPO/'FRELLED 6/viewer/palettes.py')
    table_module=helper_module('lookup_table_builder',REPO/'tools/probe_lookup_transfer.py')
    for scheme in ('viridis','hot'):
        image=bpy.data.images.new('Lookup palette '+scheme,width=256,height=1,alpha=True,float_buffer=True)
        image.colorspace_settings.name='Non-Color';image.alpha_mode='CHANNEL_PACKED';image.use_half_precision=False
        image.pixels.foreach_set(palettes.table(scheme).ravel());image.update();image.pack();image.use_fake_user=True
    image=bpy.data.images.new('FRELLED lookup table',width=256,height=256,alpha=True,float_buffer=True)
    image.colorspace_settings.name='Non-Color';image.alpha_mode='CHANNEL_PACKED';image.use_half_precision=False
    config=table_module.configuration()
    rgba=table_module.table(config,None,transfer.remap)
    image.pixels.foreach_set(rgba.ravel());image.update();image.pack();image.use_fake_user=True
    group=lookup_group(image)
    for mat in bpy.data.materials:
        if mat.get('m33_slice'):
            node=mat.node_tree.nodes.new('ShaderNodeGroup');node.node_tree=group;node.name='Lookup appearance'
            tex=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
            mat.node_tree.links.new(tex.outputs['Color'],node.inputs['Scalar'])
    for name,path in [('reference_transfer.py',REPO/'FRELLED 6/viewer/transfer.py'),
                      ('reference_shader_transfer.py',REPO/'FRELLED 6/viewer/shader_transfer.py'),
                      ('probe_lookup_transfer.py',REPO/'tools/probe_lookup_transfer.py'),
                      ('m33_lookup_probe.py',REPO/'tools/m33_lookup_probe.py')]:
        text=bpy.data.texts.new(name);text.write(path.read_text(encoding='utf-8'));text.use_module=False
    scene['frelled_transparency_probe']='4.0-lookup';scene.name='M33 transfer lookup prototype'
    starter=bpy.data.texts['START_PROBE.py'];starter.clear()
    starter.write('''# M33 TRANSFER LOOKUP PROTOTYPE
# To start, click the triangle "Run Script" button above this editor.
# Alternatively, Alt+P with the mouse over this editor runs the probe.
# Compare F (production Eevee shader) with L (lookup Eevee shader).
# The accompanying README.txt describes the brief comparison.
import bpy
exec(compile(bpy.data.texts['m33_lookup_probe.py'].as_string(),
             'm33_lookup_probe.py','exec'),{'__name__':'__main__'})
''');starter.cursor_set(0,character=0)
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,check_existing=False)
    (out/'README.txt').write_text(README,encoding='utf-8')
    members=[target,out/'README.txt']
    for name in ('transparency_path_probe.py','m33_texture_probe.py','m33_shader_probe.py','m33_lookup_probe.py','probe_lookup_transfer.py'):
        path=out/name;path.write_bytes((REPO/'tools'/name).read_bytes());members.append(path)
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in members}
    (out/'SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with zipfile.ZipFile(out.parent/(args.folder+'.zip'),'x',zipfile.ZIP_DEFLATED) as archive:
        for path in members+[out/'SHA256.json']:archive.write(path,'FRELLED_M33_Lookup_r1/'+path.name)
    (out/'build.json').write_text(json.dumps(dict(input_blend_sha256=input_hash,scalar_values=65536,
        table_bytes=rgba.nbytes,lookup_nodes=len(group.nodes),presets=list(table_module.PRESETS),hashes=manifest),indent=2)+'\n')
    bpy.context.preferences.view.show_splash=False;bpy.ops.wm.save_userpref()
    assert hashlib.sha256(source.read_bytes()).hexdigest()==input_hash
    print('M33_LOOKUP_BUILT',str(target),flush=True)


if __name__=='__main__':build()
