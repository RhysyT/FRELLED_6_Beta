"""Bounded production transfer, fallback, persistence and Eevee domain checks."""
import copy
import json
import os
from pathlib import Path
import sys
import time
import traceback
from unittest.mock import patch

sys.dont_write_bytecode = True
import bpy
import numpy as np
import OpenImageIO as oiio
from astropy.io import fits

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
sys.path.insert(0, str(REPO/'tools'))
import viewer
from viewer import (geometry, lookup_transfer, volumes, modes, jobs, work_paths,
                    saving, shared_images, scalar_encoding)
import probe_lookup_transfer as prototype

OUT = work_paths.directory('production')
checks, domain = [], []


def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS', label, flush=True)


def finish():
    deadline = time.monotonic()+120
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline, 'Worker timed out'
        jobs.poll_job(); modes.poll()
        if jobs.active and jobs.active.get('waiting_precision'):
            jobs.confirm_precision(jobs.active['token'])
        time.sleep(.01)
    assert not scene.frelled.status.startswith(('Operation failed', 'View preparation failed')), scene.frelled.status


def groups():
    return [g for g in bpy.data.node_groups if g.get('frelled_owner') == scene.get('frelled_dataset')
            and g.get('frelled_appearance_version') == 6
            and g.get('frelled_mode', '3D') == modes.current(scene)]


def configure(config):
    p = scene.frelled
    modes.updating = True
    try:
        for name, value in dict(opacity=config['opacity'], clip_alpha=config['clip'],
                brightness=config['brightness'], contrast=config['contrast'],
                affect_transparency=config['affect'], scheme=config['scheme'],
                base_colour=config['tint'], independent_colours=True,
                log_scale=config['alpha_log'], colour_log=config['colour_log']).items():
            setattr(p, name, value)
        for name, value in zip(('live_low', 'live_high', 'colour_low', 'colour_high'),
                               (*config['alpha_range'], *config['colour_range'])):
            p[name] = value
    finally:
        modes.updating = False
    geometry.set_appearance(scene)


def numerical():
    """Read every scalar's RGB and alpha from both production node paths."""
    group = groups()[0]
    for name, kind in [('Audit RGB', 'NodeSocketColor'), ('Audit Alpha', 'NodeSocketFloat'),
                       ('Audit LUT RGB', 'NodeSocketColor'), ('Audit LUT Alpha', 'NodeSocketFloat')]:
        group.interface.new_socket(name=name, in_out='OUTPUT', socket_type=kind)
    output = next(n for n in group.nodes if n.type == 'GROUP_OUTPUT')
    emission = next(n for n in group.nodes if n.type == 'EMISSION')
    mix = next(n for n in group.nodes if n.type == 'MIX_SHADER')
    for name, source in [('Audit RGB', emission.inputs['Color'].links[0].from_socket),
                         ('Audit Alpha', mix.inputs[0].links[0].from_socket),
                         ('Audit LUT RGB', group.nodes['Transfer lookup'].outputs['Color']),
                         ('Audit LUT Alpha', group.nodes['Transfer lookup'].outputs['Alpha'])]:
        group.links.new(source, output.inputs[name])
    ramp = bpy.data.images.new('PNG domain audit', width=256, height=256, alpha=True, float_buffer=True)
    ramp.colorspace_settings.name = 'Non-Color'; ramp.alpha_mode = 'CHANNEL_PACKED'
    ramp.use_half_precision = False
    rgba = np.ones((256, 256, 4), dtype=np.float32)
    rgba[:, :, :3] = (np.arange(65536, dtype=np.float32)/65535).reshape(256, 256, 1)
    ramp.pixels.foreach_set(rgba.ravel()); ramp.update()
    audit = bpy.data.scenes.new('Production domain audit')
    audit.render.engine = 'BLENDER_EEVEE'; audit.eevee.taa_render_samples = 1; audit.eevee.use_shadows = False
    audit.render.resolution_x = audit.render.resolution_y = 512; audit.render.resolution_percentage = 100
    audit.render.image_settings.file_format = 'OPEN_EXR'; audit.render.image_settings.color_depth = '32'
    audit.render.image_settings.color_mode = 'RGBA'; audit.render.dither_intensity = 0
    audit.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('Audit black'); world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0; audit.world = world
    camera_data = bpy.data.cameras.new('Audit camera'); camera_data.type = 'ORTHO'; camera_data.ortho_scale = 512
    camera = bpy.data.objects.new('Audit camera', camera_data); camera.location = (256, 256, 10)
    audit.collection.objects.link(camera); audit.camera = camera
    for i, name in enumerate(('Audit RGB', 'Audit Alpha', 'Audit LUT RGB', 'Audit LUT Alpha')):
        x, y = (i % 2)*256, (i//2)*256
        mesh = bpy.data.meshes.new('Audit quad')
        mesh.from_pydata([(x,y,0), (x+256,y,0), (x+256,y+256,0), (x,y+256,0)], [], [(0,1,2,3)])
        uv = mesh.uv_layers.new(); uv.data.foreach_set('uv', [0,0,1,0,1,1,0,1])
        ob = bpy.data.objects.new('Audit quad', mesh); audit.collection.objects.link(ob)
        mat = bpy.data.materials.new('Audit transfer'); mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links; nodes.clear()
        tex = nodes.new('ShaderNodeTexImage'); tex.image = ramp; tex.interpolation = 'Closest'
        shader = nodes.new('ShaderNodeGroup'); shader.node_tree = group
        links.new(tex.outputs['Color'], shader.inputs['Scalar'])
        emission_node = nodes.new('ShaderNodeEmission'); links.new(shader.outputs[name], emission_node.inputs['Color'])
        out = nodes.new('ShaderNodeOutputMaterial'); links.new(emission_node.outputs[0], out.inputs['Surface'])
        mesh.materials.append(mat)
    configs = [(key, prototype.configuration(key)) for key in prototype.PRESETS]
    configs += [
        ('opacity_zero', prototype.configuration(opacity=0)),
        ('opacity_one', prototype.configuration(opacity=1)),
        ('negative_brightness_no_alpha', prototype.configuration(brightness=-.2, contrast=2.3, affect=False)),
        ('zero_contrast', prototype.configuration(contrast=0, brightness=-.1)),
        ('collapsed', prototype.configuration(alpha_range=(.2,.2), colour_range=(.1,.1))),
        ('narrow', prototype.configuration(alpha_range=(.1,.10001), colour_range=(.2,.20002))),
    ]
    for name, config in configs:
        configure(config)
        expected = lookup_transfer.table(config)
        check(name+' table matches checked prototype', np.array_equal(expected,
            prototype.table(config, __import__('viewer.palettes', fromlist=['table']).table(config['scheme']),
                            __import__('viewer.transfer', fromlist=['remap']).remap)))
        path = OUT/(name+'.exr'); audit.render.filepath = str(path)
        bpy.ops.render.render(write_still=True, scene=audit.name)
        reader = oiio.ImageInput.open(str(path)); pixels = np.flipud(reader.read_image(format=oiio.FLOAT)); reader.close()
        f_rgb, f_alpha = pixels[:256,:256,:3], pixels[:256,256:,0]
        l_rgb, l_alpha = pixels[256:,:256,:3], pixels[256:,256:,0]
        rgb_error, alpha_error = float(np.abs(f_rgb-l_rgb).max()), float(np.abs(f_alpha-l_alpha).max())
        record = dict(case=name, maximum_rgb_error=rgb_error, maximum_alpha_error=alpha_error,
                      maximum_table_rgb_error=float(np.abs(l_rgb-expected[:,:,:3]).max()),
                      maximum_table_alpha_error=float(np.abs(l_alpha-expected[:,:,3]).max()))
        domain.append(record)
        check(name+' full scalar domain render', np.isfinite(pixels).all() and max(record[k] for k in record if k!='case') <= .0005)
    # Remove audit users so dataset disposal and project save test production resources only.
    for ob in list(audit.objects):
        if ob.type == 'MESH':
            for mat in list(ob.data.materials): bpy.data.materials.remove(mat)
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.scenes.remove(audit)
    for item in list(group.interface.items_tree):
        if item.name.startswith('Audit '): group.interface.remove(item)


def run():
    global scene
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save = False
    initial_pixel_size = bpy.context.scene.render.preview_pixel_size
    viewer.register(); jobs.default_workers = lambda: 2
    scene = bpy.context.scene; scene['frelled_viewer'] = True
    for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
    check('Adding controls preserves pixel size', initial_pixel_size == scene.render.preview_pixel_size)
    p, e = scene.frelled, scene.frelled_encoding
    e.renderer = 'EEVEE'  # Native lookup/precision oracle, independent of the viewport default.
    source = OUT/'tiny.fits'
    fits.writeto(source, np.geomspace(.001, 1., 120).astype('f4').reshape(4,5,6), overwrite=True)
    p.filepath = str(source); p.data_min, p.data_max = .001, 1.
    p['live_low'], p['live_high'] = .001, 1.
    e.encoding = 'LOG'; p.log_scale = True
    for storage in scalar_encoding.FORMATS:
        e.storage = storage; jobs.start_job(scene, 'export'); finish()
        active = storage.startswith('PNG')
        check(storage+' chooses intended production route', all(bool(g.get('frelled_lookup_active')) == active for g in groups()))
    e.storage = 'PNG16'; jobs.start_job(scene, 'export'); finish()
    g = groups()[0]; lookup = g.nodes['Transfer lookup'].image
    check('Lookup is full precision channel-packed float', lookup.is_float and not lookup.use_half_precision and lookup.alpha_mode == 'CHANNEL_PACKED')
    with patch.object(lookup_transfer, 'table', side_effect=AssertionError('Unchanged transfer rebuilt')):
        geometry.set_appearance(scene); geometry.apply_projection(scene, 'XY', False)
    check('Unchanged controls and projection do not rebuild table', True)
    p.opacity = .37
    check('Opacity edits update table', np.isclose(max(lookup.pixels[3::4]), .37))
    e.half = True
    check('Half precision falls back immediately', not groups()[0].get('frelled_lookup_active'))
    e.half = False
    check('Full precision restores lookup', groups()[0].get('frelled_lookup_active'))
    p.velocity_enabled = True
    check('Velocity colouring falls back', not groups()[0].get('frelled_lookup_active'))
    p.velocity_enabled = False
    check('Ordinary colour restores lookup', groups()[0].get('frelled_lookup_active'))
    numerical()
    configure(prototype.configuration('viridis', opacity=.37))
    expected = np.array(groups()[0].nodes['Transfer lookup'].image.pixels[:])
    scene.render.preview_pixel_size = '2'
    shared_images.pack(scene)
    project = OUT/'Project'; project.mkdir(exist_ok=True)
    saving.save_project(str(project/'lookup.blend'))
    check('Lookup packed by supported save', groups()[0].nodes['Transfer lookup'].image.packed_file is not None)
    bpy.ops.wm.open_mainfile(filepath=str(project/'lookup.blend'), use_scripts=False)
    scene = bpy.context.scene; p, e = scene.frelled, scene.frelled_encoding
    check('Saved lookup pixels survive reopen', np.array_equal(expected, groups()[0].nodes['Transfer lookup'].image.pixels[:]))
    check('Saved viewport pixel size survives reopen', scene.render.preview_pixel_size == '2')
    p.opacity = .61
    check('Reopened controls update lookup', np.isclose(max(groups()[0].nodes['Transfer lookup'].image.pixels[3::4]), .61))
    # Simulate a preceding production viewer by removing just the added branch.
    g = groups()[0]; lookup_transfer.route(g, False)
    legacy = g.nodes['Existing appearance']; out = next(n for n in g.nodes if n.type == 'GROUP_OUTPUT')
    g.links.new(legacy.inputs[0].links[0].from_socket, out.inputs['Shader'])
    g.nodes.remove(legacy); g.nodes.remove(g.nodes['Transfer lookup'])
    geometry.set_appearance(scene)
    check('Existing v6 group gains lookup without losing Spectral socket', g.get('frelled_lookup_active') and 'Spectral' in [s.name for s in g.interface.items_tree])
    modes.request_mode(scene, '2D'); finish()
    check('Opaque 2D remains existing shader', all(not g.get('frelled_lookup_active') for g in groups()))
    modes.request_mode(scene, '3D'); finish()
    check('3D return restores lookup', all(g.get('frelled_lookup_active') for g in groups()))
    other = scene.copy(); other.frelled_encoding.half = True
    original = groups()[0]
    other_groups = [g for g in bpy.data.node_groups if g.get('frelled_owner') == other['frelled_dataset']]
    check('Copied scene precision isolates lookup route', original.get('frelled_lookup_active') and
          other['frelled_dataset'] != scene['frelled_dataset'] and all(not g.get('frelled_lookup_active') for g in other_groups))
    other_token = other['frelled_dataset']; bpy.data.scenes.remove(other); geometry.dispose_dataset(other_token)
    jobs.start_job(scene, 'export', volume_action='add', source=str(source)); finish()
    check('Multiple volumes use existing shader', len(volumes.entries(scene)) == 2 and all(not g.get('frelled_lookup_active') for g in groups()))
    volumes.structural(scene, 'component', component=True); finish()
    check('Paired components use existing shader', scene.get('frelled_components') and all(not g.get('frelled_lookup_active') for g in groups()))
    volumes.structural(scene, 'remove'); finish()
    # Clear pairing through the normal structural action after removing its companion.
    volumes.structural(scene, 'component', component=False); finish()
    check('Single unpaired volume regains lookup', len(volumes.entries(scene)) == 1 and all(g.get('frelled_lookup_active') for g in groups()))
    token = scene['frelled_dataset']; geometry.dispose_dataset(token)
    check('Dataset disposal removes lookup resources', not any(im.get('frelled_owner') == token for im in bpy.data.images))
    viewer.unregister(); viewer.register()
    check('Viewer registration lifecycle survives', hasattr(scene, 'frelled_encoding'))


if __name__ == '__main__':
    report = {}
    try:
        run(); report['passed'] = True
    except BaseException:
        report.update(passed=False, error=traceback.format_exc())
        traceback.print_exc()
    report.update(checks=checks, domain=domain)
    (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
    if not report['passed']: raise RuntimeError(report['error'])
