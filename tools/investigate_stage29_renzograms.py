"""Bounded combined-mesh feasibility and evaluated channel-change timings."""
import json
from pathlib import Path
import sys
import time
import bpy
import numpy as np
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import renzogram_geometry as geometry, renzograms, work_paths
viewer.register()
scene = bpy.context.scene
bpy.context.preferences.use_preferences_save = False
owner = bpy.data.objects.new('Investigation', None); scene.collection.objects.link(owner)
p = scene.frelled_mapping.renzogram
reports = []
for count, points in ((100, 100), (1000, 100), (100, 1000)):
    theta = np.linspace(0, 2*np.pi, points, endpoint=False)
    xy = np.column_stack((50+20*np.cos(theta), 50+20*np.sin(theta)))
    channels = [(i, [(xy, True)]) for i in range(count)]
    staged = []
    start = time.perf_counter()
    ob = geometry.build(scene, owner, channels, staged)
    ob['frelled_renzogram_ranges'] = dict(GLOBAL=[0, count], LOCAL=[0, count], SELECTED=[0,count])
    geometry.apply(ob, p)
    geometry.update(ob, 2., None)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    full = ob.evaluated_get(depsgraph).data
    assert len(full.vertices) == count*points*4, len(full.vertices)
    assert geometry.COLOUR in full.color_attributes, list(full.attributes.keys())
    build_seconds = time.perf_counter()-start
    samples = []
    for channel in range(20):
        start = time.perf_counter()
        geometry.update(ob, 2., channel)
        bpy.context.view_layer.update()
        evaluated = ob.evaluated_get(depsgraph).data
        assert len(evaluated.vertices) == points*4
        positions = np.empty(points*4*3, dtype=np.float32)
        evaluated.vertices.foreach_get('co', positions)
        assert np.allclose(positions.reshape(-1,3)[:,1], channel*2, atol=p.thickness*1.01)
        samples.append(time.perf_counter()-start)
    reports.append(dict(channels=count, points_per_channel=points, build_seconds=build_seconds,
                        median_channel_seconds=float(np.median(samples)), maximum_channel_seconds=max(samples)))
    mesh = ob.data; group = ob.modifiers[0].node_group; material = mesh.materials[0]
    bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(mesh)
    bpy.data.node_groups.remove(group); bpy.data.materials.remove(material)
out = work_paths.directory('Stage29 renzograms')
(out/'investigation.json').write_text(json.dumps(reports, indent=2))
print(json.dumps(reports, indent=2))
