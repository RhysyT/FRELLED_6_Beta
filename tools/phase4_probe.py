"""Isolated API inventory for the Phase 4 feasibility study."""
import bpy
import json
import os
from pathlib import Path

bpy.context.preferences.use_preferences_save = False
p = bpy.data.pointclouds.new('Probe')
n = bpy.data.node_groups.new('Probe', 'GeometryNodeTree')
report = {'version': bpy.app.version_string, 'build': bpy.app.build_hash.decode(),
          'pointcloud_methods': [x for x in dir(p) if not x.startswith('_')],
          'points_methods': [x for x in dir(p.points) if not x.startswith('_')],
          'nodes': {}}
for name in ['GeometryNodeMeshToPoints', 'GeometryNodePointsToVolume',
             'GeometryNodeInstanceOnPoints', 'GeometryNodeSetPointRadius',
             'GeometryNodePoints', 'GeometryNodeInputRadius',
             'ShaderNodeAttribute', 'ShaderNodeEmission']:
    try:
        node = n.nodes.new(name)
        report['nodes'][name] = {'inputs': [s.name for s in node.inputs], 'outputs': [s.name for s in node.outputs]}
    except Exception as exc:
        report['nodes'][name] = str(exc)
report['particle_settings'] = hasattr(bpy.types, 'ParticleSettings')
report['material_surface_modes'] = [i.identifier for i in bpy.types.Material.bl_rna.properties['surface_render_method'].enum_items]
print('PHASE4_API', json.dumps(report), flush=True)
