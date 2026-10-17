"""Read-only inventory/export; compatible with Blender 2.79's Python 3.5.

Run with --factory-startup --disable-autoexec COPY.blend --python this.py
and pass the output directory after --. Never saves the Blender file.
"""
import bpy
import collections
import hashlib
import json
import os
import re
import sys

out = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
os.makedirs(out, exist_ok=True)
scripts = []
used = set()
for text in bpy.data.texts:
    name = re.sub(r'[^A-Za-z0-9_.-]', '_', text.name)
    if name.lower() in used:
        raise RuntimeError('Export filename collision: ' + name)
    used.add(name.lower())
    content = text.as_string().encode('utf-8')
    with open(os.path.join(out, name), 'wb') as handle:
        handle.write(content)
    scripts.append(dict(name=text.name, export=name, filepath=text.filepath,
                        use_module=text.use_module, bytes=len(content),
                        lines=len(content.splitlines()),
                        sha256=hashlib.sha256(content).hexdigest()))

def serial(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, bpy.types.ID):
        return dict(datablock=value.name, type=type(value).__name__)
    if hasattr(value, 'keys'):
        return {key: serial(value[key]) for key in value.keys()}
    try:
        return [serial(v) for v in value]
    except TypeError:
        return repr(value)

def props(item):
    return {key: serial(item[key]) for key in item.keys()}

def drivers(item):
    data = item.animation_data
    return [dict(path=f.data_path, expression=f.driver.expression)
            for f in data.drivers] if data else []

def node_info(material):
    if not material.node_tree:
        return None
    tree = material.node_tree
    return dict(nodes=[dict(name=n.name, type=n.bl_idname,
                            inputs={s.name: repr(s.default_value) for s in n.inputs if hasattr(s, 'default_value')})
                       for n in tree.nodes],
                links=[dict(source=l.from_node.name, output=l.from_socket.name,
                            target=l.to_node.name, input=l.to_socket.name) for l in tree.links])

preferences = getattr(bpy.context, 'preferences', None) or bpy.context.user_preferences
autoexec = getattr(preferences.system, 'use_scripts_auto_execute', None)
if autoexec is None:
    autoexec = preferences.filepaths.use_scripts_auto_execute

report = dict(blender=bpy.app.version_string, source=bpy.data.filepath,
              autoexec=autoexec,
              texts=scripts,
              counts={name: len(getattr(bpy.data, name)) for name in
                      ['objects', 'meshes', 'materials', 'textures', 'images', 'scenes', 'texts']},
              object_types=dict(collections.Counter(o.type for o in bpy.data.objects)),
              scenes=[dict(name=s.name, properties=props(s), engine=s.render.engine,
                           layers=list(getattr(s, 'layers', [])), objects=len(s.objects), drivers=drivers(s))
                      for s in bpy.data.scenes],
              screens=[dict(name=s.name, areas=[a.type for a in s.areas]) for s in bpy.data.screens],
              objects=[dict(name=o.name, type=o.type, layers=list(getattr(o, 'layers', [])),
                            hide=getattr(o, 'hide', getattr(o, 'hide_viewport', False)), hide_render=o.hide_render,
                            properties=props(o), drivers=drivers(o)) for o in bpy.data.objects],
              images=[dict(name=i.name, filepath=i.filepath, source=i.source,
                           size=list(i.size), packed=bool(i.packed_file)) for i in bpy.data.images],
              materials=[dict(name=m.name, use_nodes=m.use_nodes, nodes=node_info(m),
                              blend_method=getattr(m, 'blend_method', None),
                              texture_slots=[dict(texture=t.texture.name if t.texture else None,
                                                  use_map_alpha=t.use_map_alpha,
                                                  use_map_color_diffuse=t.use_map_color_diffuse)
                                             for t in getattr(m, 'texture_slots', []) if t]) for m in bpy.data.materials])
with open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8') as handle:
    json.dump(report, handle, indent=2, sort_keys=True)
print('EXPORT_COMPLETE: {} texts; {}'.format(len(scripts), report['counts']))
