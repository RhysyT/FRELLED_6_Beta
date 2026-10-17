import bpy

print('ISOSURFACE_BLEND_MATERIALS')
print('COUNTS', len(bpy.data.materials), len(bpy.data.objects), len(bpy.data.node_groups), len(bpy.data.libraries))
print('MATERIAL_NAMES', [m.name for m in bpy.data.materials][:50])
for mat in bpy.data.materials:
    if 'ray' in mat.name.lower() or 'iso' in mat.name.lower():
        print(mat.name, 'diffuse', tuple(mat.diffuse_color), 'render', mat.surface_render_method,
              'nodes', [(n.name, n.type) for n in mat.node_tree.nodes] if mat.use_nodes else [])
print('ISOSURFACE_BLEND_OBJECTS', [(o.name, o.type) for o in bpy.data.objects][:25])
print('TEXTS', [(t.name,len(t.as_string())) for t in bpy.data.texts])
print('SCENES', [(s.name,list(s.keys()),s.render.engine) for s in bpy.data.scenes])
print('WORLDS', [(w.name,w.use_nodes,[(n.name,n.type) for n in w.node_tree.nodes] if w.use_nodes else []) for w in bpy.data.worlds])
for t in bpy.data.texts:
    body=t.as_string()
    if any(word in body.lower() for word in ('x-ray','isosurf','material','alpha')):
        print('RELEVANT_TEXT',t.name,body[:1500])
        lines=body.splitlines()
        for i,line in enumerate(lines):
            if any(k in line.lower() for k in ('nodes.new','blend_method','alpha','diffuse_color','mixshader','bsdf','material')):
                print('SCRIPT_LINE',i+1,line[:180])
