"""Build the portable, manually started renderer comparison with no FITS inputs."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import zipfile

import bpy

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6/viewer'))
import work_paths

README = '''TRANSPARENT STACK COMPARISON, r1

This compares the same geometry through Eevee and a direct GPU drawing path.
There are no FITS images or FRELLED installation dependencies.

STARTING WITHOUT COMMANDS
1. Extract the entire ZIP to a writable folder.
2. Open Transparency_Path_Probe.blend in Blender 5.2.1.
3. The large text editor shows START_PROBE.py. Its header has a triangle
   button, "Run Script". Clicking it starts this supplied diagnostic controller.
   Alternatively, with the mouse over that editor, Alt+P runs the script.
4. The 3D viewport sidebar now has a "Probe" tab and the comparison controls.
   If the sidebar is hidden, N with the mouse over the viewport shows it.

Scripts are not run automatically by the blend. No change to global script
trust is needed. On reopening the file, the same start step is needed again.
Please use a separate Blender window from any unsaved FRELLED work.

FIRST COMPARISON
The starting point is 80 planes, pixel size 1 and one Eevee sample. The full
stack remains the same size at every plane count. All planes have the same
colour and opacity, so adding planes deliberately makes the stack more opaque.

To compare the methods, keep the window size and view unchanged and select:
  A: Eevee, separate materials -- one material per plane
  B: Eevee, shared material -- one material for the entire stack
  C: Direct GPU -- a simple shader and ordered triangles, bypassing Eevee

Small manual rotations, panning and zooming work normally. "Reset view" returns
to the shared starting view without altering other settings. There is no
automatic projection switching. Each method uses exactly the same planes.
The shared plane counts are 0 (empty baseline), 40, 80, 160 and 300.

Given Gallifrey's reported temperature, brief comparisons at moderate zoom are
enough. There is no need to reproduce the >100 C condition. "Pause drawing"
hides the stack and stops a short sample. Let the GPU cool between trials.
If normal brief use still drives the temperature excessively high, further
performance comparisons can wait for the cooling issue to be checked.

The first useful result is A versus B versus C at 80 planes, then 300 if the
temperature permits. Which are smooth, usable, or very laggy? Does C show the
same blue stack? A screenshot is useful if the shape/colour differs markedly.
The 0-plane baseline helps identify lag unrelated to the translucent stack.
Counts 40 and 160 can narrow down where performance deteriorates.

SECOND COMPARISON
"Viewport pixel size" supports 1, 2 and 4 for all methods. Use 1 for the primary
comparison. C uses a lower-resolution buffer for 2 and 4, whereas A/B use
Blender's native setting. Their upscaling/edge treatment may differ.

"Eevee samples" offers 1, 16 or Unlimited. FRELLED currently uses 0 in Blender,
which means Unlimited. The probe starts at 1 to avoid continuous refinement.
This control affects A/B only. A short comparison of 1 against Unlimited can
show whether stationary GPU use and responsiveness change. Afterwards, 1 or
"Pause drawing" avoids leaving an unlimited sample test running.

OPTIONAL SHORT MEASUREMENTS
After compilation and the initial draw have settled, "Record short sample"
makes eight small rotations from the current view, then restores it. Two are
warm-ups and six are recorded. It stops early if a redraw takes over one second,
or if no completed redraw is received within five seconds. "Pause drawing"
cancels it. There is no automatic repeat, all-method sweep, or deep zoom.

Times measure request-to-drawing-callback wall time, including Blender event
scheduling and a one-pixel GPU readback. Blender's final viewport composition
and presentation occur later and are excluded. These are NOT GPU-only timings
or FPS. They provide supporting evidence alongside manual responsiveness.
The waiting interval between samples is excluded. Two or three short repeats
at unchanged settings are useful only if temperatures permit. If resizing the
window or navigating during a sample, its result should be disregarded.

"Save report" opens a file chooser and writes hardware details, the current
settings/view, optional notes, and all short samples collected in this session.
It does not overwrite an existing report. Saving a report does not save the
blend. Reports are lost from memory when this Blender session is closed, unless
saved. A report plus brief subjective observations is sufficient.

WHAT THIS TEST DOES NOT ESTABLISH
This is a uniform-transparency feasibility test, not a new FRELLED renderer.
There is no texture sampling, scientific transfer function, clipping, axes,
selection of the custom-drawn volume, multivolume blending or export integration.
Native A/B objects remain selectable with selection outlines available. C is
only a custom drawing. All paths retain every layer, without backface culling,
depth rejection between layers or early opacity termination.

C blends into an RGBA16F buffer, then copies it in an additional full-screen
pass over a Solid viewport before Blender's display conversion. A/B use Eevee Material
Preview, Standard colour management, a black world and no shadows. Thus C
includes its own buffer/composition cost but does not include Eevee's base cost.
Similar images and matching geometry make this a useful path comparison, not
an assertion that the two pipelines are identical. Uniform colour cannot prove
correct ordering for a real textured cube.

The script disables preference autosaving for this diagnostic session. No normal
preferences are saved and no FRELLED runtime, drivers or scientific assets are
modified. The "Probe" controls are removed when another blend is opened.

OPTIONAL GALLIFREY TERMINAL LAUNCH
From the extracted folder, the following starts the same probe directly:
/home/rhys/Programs/blender-5.2.1-linux-x64/blender --factory-startup --disable-autoexec Transparency_Path_Probe.blend --python transparency_path_probe.py

On another machine the executable path needs to match that Blender installation.
The manual "Run Script" method above requires no terminal.
'''


def build():
    parser = argparse.ArgumentParser()
    parser.add_argument('--folder', default='transparency-path-r1')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if Path(args.folder).name != args.folder or args.folder in ('.', '..'):
        raise ValueError('Expected a simple new output folder name')
    out = work_paths.directory(args.folder)
    target = out / 'Transparency_Path_Probe.blend'
    if target.exists():
        raise FileExistsError(target)
    if len(str(out / 'probe-results-20261120-123456.json')) >= 240:
        raise ValueError('Choose a shorter job root')
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.filepaths.save_version = 0
    source = REPO / 'tools/transparency_path_probe.py'
    spec = importlib.util.spec_from_file_location('probe_build_helpers', source)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    scene = bpy.context.scene
    scene.name = 'Transparent stack comparison'
    scene[probe.MARKER] = probe.VERSION
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_samples = scene.eevee.taa_render_samples = 1
    scene.eevee.use_taa_reprojection = scene.eevee.use_shadows = False
    scene.render.anisotropic_filter = 'FILTER_0'
    scene.render.preview_pixel_size = '1'
    scene.render.dither_intensity = 0
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    world = bpy.data.worlds.new('Black background')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0,0,0,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
    scene.world = world
    shared = probe.material('Shared minimal material')
    for count in (40,80,160,300):
        for mode in ('A','B'):
            mesh = bpy.data.meshes.new(f'{mode}_{count:03d}')
            mesh.from_pydata(probe.points(count), [], [tuple(range(4*i,4*i+4)) for i in range(count)])
            if mode == 'A':
                for i in range(count):
                    mesh.materials.append(probe.material(f'{mode}_{count:03d}_{i:03d}'))
                    mesh.polygons[i].material_index = i
            else:
                mesh.materials.append(shared)
            ob = bpy.data.objects.new(mesh.name, mesh)
            scene.collection.objects.link(ob)
            ob['probe_mode'], ob['probe_count'] = mode, count
            mesh.update()
    bpy.context.view_layer.update()
    for ob in scene.objects:
        hidden = ob.name != 'A_080'
        ob.hide_set(hidden)
        ob.hide_render = hidden
    controller = bpy.data.texts.new('transparency_path_probe.py')
    controller.write(source.read_text(encoding='utf-8'))
    starter = bpy.data.texts.new('START_PROBE.py')
    starter.write('''# TRANSPARENT STACK COMPARISON
#
# To start, click the triangle "Run Script" button in this editor's header.
# Alternatively, Alt+P with the mouse over this editor runs this script.
# The comparison controls will appear in the 3D viewport's "Probe" sidebar.
# No global script-trust changes or terminal commands are needed.
#
# This runs the diagnostic controller embedded in this supplied file.
import bpy
exec(compile(bpy.data.texts['transparency_path_probe.py'].as_string(),
             'transparency_path_probe.py', 'exec'), {'__name__': '__main__'})
''')
    help_text = bpy.data.texts.new('READ_ME')
    help_text.write(README)
    for text in bpy.data.texts:
        text.use_module = False
    for screen in (bpy.context.window.screen,):
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.shading.type = 'MATERIAL'
                space.shading.use_scene_world = space.shading.use_scene_lights = True
                space.shading.background_type = 'WORLD'
                space.shading.light = 'FLAT'
                space.shading.show_shadows = space.shading.show_cavity = False
                space.overlay.show_floor = space.overlay.show_axis_x = space.overlay.show_axis_y = False
                space.overlay.show_cursor = space.overlay.show_extras = space.overlay.show_text = False
                space.overlay.show_outline_selected = space.overlay.show_overlays = True
                space.show_gizmo = False
                space.show_region_ui = True
                space.clip_start, space.clip_end = .01, 10000
    probe.reset_view()
    starter.cursor_set(0, character=0)
    main = next(a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D')
    main.type = 'TEXT_EDITOR'
    main.spaces.active.text = starter
    main.spaces.active.show_line_numbers = False
    main.spaces.active.show_word_wrap = True
    main.spaces.active.font_size = 16
    main.spaces.active.top = 0
    # A diagnostic fixture, not a scientific project save.
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, check_existing=False)
    (out / source.name).write_bytes(source.read_bytes())
    (out / 'README.txt').write_text(README, encoding='utf-8')
    members = [target, out/source.name, out/'README.txt']
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in members}
    (out/'SHA256.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    zip_path = out.parent / (args.folder+'.zip')
    with zipfile.ZipFile(zip_path, 'x', zipfile.ZIP_DEFLATED) as archive:
        for path in members+[out/'SHA256.json']:
            archive.write(path, 'FRELLED_Transparency_Path_r1/'+path.name)
    # First-run GUI preparation is restricted to the asserted disposable profile.
    bpy.context.preferences.view.show_splash = False
    bpy.ops.wm.save_userpref()
    print('TRANSPARENCY_PATH_BUILT '+json.dumps(dict(blend=str(target), package=str(zip_path), hashes=manifest)), flush=True)


if __name__ == '__main__':
    build()
