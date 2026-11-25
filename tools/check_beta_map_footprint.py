"""Native-pixel maps cropped to fractional regions, plus spectral-header policy."""
import json
import os
from pathlib import Path
import sys

import bpy
import numpy as np
from astropy.io import fits
from mathutils import Vector

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import coordinates, fits_headers, maps, maps_science, region_axes, regions, work_paths
from regression_paths import setup_project

OUT = work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/footprint')
bpy.context.preferences.use_preferences_save = False
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == OUT.parent/'resources/config'
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
setup_project()
for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
report = {'checks': {}, 'examples': []}


def check(name, condition):
    report['checks'][name] = bool(condition)
    assert condition, name


try:
    header = fits.Header({'CTYPE3': 'VRAD', 'CUNIT3': 'm/s', 'RESTFRQ': 1420405750.,
                          'CRPIX3': 1., 'CRVAL3': 1000., 'CDELT3': 2000., 'BUNIT': 'Jy/beam'})
    cube = np.arange(1, 121, dtype=float).reshape(4, 5, 6)
    path = OUT/'pixels.fits'
    fits.writeto(path, cube, header, overwrite=True)
    points = [[0, 0, 0], [2, 3, 2]]
    native = coordinates.Source(path, '1420 MHz')
    changed = coordinates.Source(path, '1200 MHz')
    check('default_ignores_gui_rest', np.array_equal(native.evaluate(points), changed.evaluate(points)))
    check('default_uses_header_rest', changed.spec_wcs.wcs.restfrq == header['RESTFRQ'])
    optical = coordinates.Source(path, '1420 MHz', 'FELO')
    check('optical_uses_gui_rest', not np.allclose(optical.evaluate(points)[:, 2],
          coordinates.Source(path, '1200 MHz', 'FELO').evaluate(points)[:, 2]))
    base = fits_headers.original(path)
    edited = fits.Header.fromstring(base['header'])
    edited['RESTFRQ'] = 1300000000.
    edited['CRVAL3'] = 8000.
    with fits_headers.using(fits_headers.edited_record(base, edited)):
        source = coordinates.Source(path, '1200 MHz')
        check('default_respects_header_edits', source.spec_wcs.wcs.restfrq == 1300000000.
              and np.allclose(source.evaluate(points)[:, 2], [8., 12.]))
    check('header_edits_do_not_write_source', fits.getheader(path)['RESTFRQ'] == 1420405750.)
    prop = scene.frelled_analysis.bl_rna.properties['convention']
    check('spectral_tooltip_header', prop.name == 'Spectral axis convention')
    check('default_tooltip', prop.enum_items['DEFAULT'].description ==
          'Use the native spectral quantity, rest frequency, and convention. Overrides the GUI value.')

    # Explicit expected slices include both sorts of fractional edge: the old
    # centre-only policy either overran the region or left part of it empty.
    cases = [
        ('integer', [[1, 1, 0], [5, 4, 3]], (1, 5, 1, 4)),
        ('overrun', [[1.2, 1.15, 0], [4.8, 3.85, 3]], (1, 5, 1, 4)),
        ('underfill', [[.8, .85, 0], [5.2, 4.15, 3]], (0, 6, 0, 5)),
        ('mixed', [[1.7, 1.2, 0], [4.7, 3.2, 3]], (1, 5, 1, 4)),
        ('narrow', [[1.6, 1.6, 0], [1.7, 1.7, 3]], (1, 2, 1, 2)),
        ('lower_edge', [[-1.2, -1.3, 0], [3.2, 2.8, 3]], (0, 4, 0, 3)),
        ('upper_edge', [[2.8, 2.2, 0], [7.2, 6.3, 3]], (2, 6, 2, 5)),
        ('all_edges', [[-1.2, -1.3, 0], [7.2, 6.3, 3]], (0, 6, 0, 5)),
    ]
    settings = dict(scaling='NORMALISED', minimum=0., maximum=1., stretch='LINEAR',
                    palette='jet', reverse=False, brightness=1., contrast=1.,
                    display='OPAQUE', opacity=1.)
    retained = []
    for name, box, (x0, x1, y0, y1) in cases:
        cutout = cube[:, y0:y1, x0:x1]
        velocity = np.arange(1, 8, 2)[:, None, None]
        mean = (cutout*velocity).sum(axis=0)/cutout.sum(axis=0)
        expected = {'FLUX': cutout.sum(axis=0)*2, 'PEAK': cutout.max(axis=0),
                    'MOMENT1': mean,
                    'MOMENT2': np.sqrt((cutout*velocity**2).sum(axis=0)/cutout.sum(axis=0)-mean**2)}
        owner = regions.create(bpy.context, name+'_001', 'CUBOID',
            ((box[0][0]+box[1][0])/2, 1.5, (box[0][1]+box[1][1])/2),
            np.diag((box[1][0]-box[0][0], 3., box[1][1]-box[0][1])))
        owner.hide_render = True
        for key in maps.KEYS:
            tag = name+'_'+key.lower()
            result = maps_science.extract(path, box, key)
            check(tag+'_pixels', np.allclose(result['data'], expected[key]))
            ob = maps.build(scene, owner, result, settings)
            xy = np.array([(v.co.x, v.co.z) for v in ob.data.vertices])
            target_low = np.maximum(box[0][:2], [0, 0])
            target_high = np.minimum(box[1][:2], [6, 5])
            check(tag+'_face', len(ob.data.vertices) == 4 and len(ob.data.polygons) == 1
                  and np.allclose(xy.min(axis=0), target_low)
                  and np.allclose(xy.max(axis=0), target_high))
            # Converting UVs back to FITS positions must recover each corner,
            # preserving the location and size of every original pixel.
            uv = np.array([loop.uv[:] for loop in ob.data.uv_layers.active.data])
            check(tag+'_alignment', np.allclose(uv*[x1-x0, y1-y0]+[x0, y0], xy))
            image = ob.data.materials[0].node_tree.nodes['Map'].image
            check(tag+'_native_image', tuple(image.size) == (x1-x0, y1-y0))
            if key == 'FLUX' and name in ('overrun', 'underfill', 'lower_edge', 'upper_edge'):
                retained.append((name, box, ob))
            else:
                maps.remove(ob)
        report['examples'].append(dict(name=name, bounds=box, low=[x0, y0], high=[x1, y1]))
    low, high = maps_science.extent(cases[2][1], cube.shape)
    check('flux_sum_keeps_centre_selection', list(low) == [1, 1, 0] and list(high) == [5, 4, 4])
    for box in ([[7, 1, 0], [8, 2, 3]], [[-2, 1, 0], [-1, 2, 3]]):
        try:
            maps_science.extract(path, box, 'FLUX')
        except ValueError:
            pass
        else:
            raise AssertionError('Outside-cube extraction accepted')
    check('outside_cube_rejected', True)

    scene.frelled.spectral_stretch = 2.7
    owner = regions.create(bpy.context, 'Transformed_001', 'CUBOID',
                           (3.15, 4.05, 2.5), np.diag((4.6, 8.1, 2.8)))
    scene.frelled_analysis.filepath = str(path)
    box = region_axes.bounds(scene, owner)
    check('fractional_operator_generation', maps.generate(bpy.context, 'FLUX') == 1)
    generated = next(ob for ob in maps.objects(scene) if ob.get('frelled_mapping_region') == owner)
    xy = np.array([(v.co.x, v.co.z) for v in generated.data.vertices])
    check('transformed_region_face', np.allclose(xy.min(axis=0), box[0][:2])
          and np.allclose(xy.max(axis=0), box[1][:2]))
    maps.remove(generated)
    owner.hide_render = True

    # Render four independently clipped production materials. Yellow outlines
    # show the requested region, including its portion outside the data cube.
    scene['frelled_viewer'] = False
    for ob in scene.objects:
        ob.hide_render = not bool(ob.get('frelled_scientific_map'))
    for coll in bpy.data.collections:
        if coll.get('frelled_scientific_map_legend'):
            coll.hide_render = True
    line_mat = bpy.data.materials.new('Requested region outline')
    line_mat.use_nodes = True
    nodes = line_mat.node_tree.nodes
    nodes.clear()
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (1., .8, .05, 1.)
    line_mat.node_tree.links.new(emission.outputs[0], nodes.new('ShaderNodeOutputMaterial').inputs[0])
    for index, (name, box, ob) in enumerate(retained):
        dx, dz = (index % 2)*10, -(index//2)*9
        ob.location = (dx, 0, dz)
        curve = bpy.data.curves.new(name+' region', 'CURVE')
        curve.dimensions = '3D'; curve.bevel_depth = .025; curve.bevel_resolution = 0
        spline = curve.splines.new('POLY'); spline.points.add(3)
        spline.use_cyclic_u = True
        for point, (x, z) in zip(spline.points, ((box[0][0], box[0][1]), (box[1][0], box[0][1]),
                                               (box[1][0], box[1][1]), (box[0][0], box[1][1]))):
            point.co = (x+dx, -.05, z+dz, 1)
        outline = bpy.data.objects.new(name+' outline', curve)
        scene.collection.objects.link(outline); curve.materials.append(line_mat)
        text = bpy.data.curves.new(name+' title', 'FONT'); text.body = name.replace('_', ' ')
        text.size = .5; text.materials.append(line_mat)
        label = bpy.data.objects.new(name+' title', text)
        scene.collection.objects.link(label); label.location = (dx, -.05, dz+6.8)
        label.rotation_euler = (np.pi/2, 0, 0)
    camera = bpy.data.objects.new('Footprint camera', bpy.data.cameras.new('Footprint camera'))
    scene.collection.objects.link(camera)
    camera.location = (8, -30, -.5)
    camera.rotation_euler = (Vector((8, 0, -.5))-camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'; camera.data.ortho_scale = 25
    scene.camera = camera; scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 880; scene.render.resolution_y = 760; scene.render.resolution_percentage = 100
    scene.world.color = (.025, .025, .025)
    scene.render.filepath = str(OUT/'fractional-maps.png')
    bpy.ops.render.render(write_still=True)
    check('render_written', (OUT/'fractional-maps.png').is_file())
    scene['frelled_viewer'] = True
    snapshots = {ob.name: (np.array([v.co[:] for v in ob.data.vertices]),
                           np.array([loop.uv[:] for loop in ob.data.uv_layers.active.data]))
                 for _, _, ob in retained}
    from viewer.saving import save_project
    saved = OUT/'fractional-maps.blend'
    save_project(filepath=str(saved))
    bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False)
    for name, (vertices, uv) in snapshots.items():
        ob = bpy.context.scene.objects[name]
        check(name+'_reopened_geometry', np.array_equal(vertices, [v.co[:] for v in ob.data.vertices])
              and np.array_equal(uv, [loop.uv[:] for loop in ob.data.uv_layers.active.data]))
        check(name+'_reopened_image', ob.data.materials[0].node_tree.nodes['Map'].image.packed_file is not None)
    report['passed'] = True
finally:
    (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print('MAP_FOOTPRINT', sum(report['checks'].values()), '/', len(report['checks']), 'passed', flush=True)
