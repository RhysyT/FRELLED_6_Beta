"""Saved per-region spectral colour bars, fixed in the XY/front plane."""
from . import component_visibility
import json
import uuid
import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from . import axes, coordinates, palettes

from . import legend_typography

_signatures = {}


def collections(scene):
    return [c for c in scene.collection.children if c.get('frelled_renzogram_legend')]


def visible(scene, coll):
    owner = coll.get('frelled_mapping_region')
    from . import isosurface_legend, regions
    return (owner is not None and owner.name in scene.objects and
            not regions.figure_hidden(owner) and not component_visibility.slice_hidden(owner) and
            not coll.get('frelled_mapping_hidden', False) and
            not isosurface_legend.replaces(scene, owner))


def replaces(scene, owner):
    return any(c.get('frelled_mapping_region') == owner and visible(scene, c) for c in collections(scene))


def any_visible(scene):
    return any(visible(scene, c) for c in collections(scene))


def dispose(coll):
    token = coll['frelled_renzogram_legend']
    _signatures.pop(coll.as_pointer(), None)
    for ob in list(coll.objects):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if data and not data.users:
            (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.curves).remove(data)
    bpy.data.collections.remove(coll)
    for mat in list(bpy.data.materials):
        if mat.get('frelled_renzogram_legend') == token and not mat.users: bpy.data.materials.remove(mat)
    for image in list(bpy.data.images):
        if image.get('frelled_renzogram_legend') == token and not image.users: bpy.data.images.remove(image)


def remove_owner(owner):
    for coll in list(bpy.data.collections):
        if coll.get('frelled_renzogram_legend') and coll.get('frelled_mapping_region') == owner: dispose(coll)


def spectral_model(scene, path, bounds):
    p = scene.frelled_analysis
    model = coordinates.build_model(path, p.rest_frequency, p.convention, p.sky, bounds=bounds, projections=('XY',),axes_to_build=(2,))
    edge = next(e for e in model['projections']['XY']['edges'] if e['axis'] == 2 and e['sides'] == [0,0])
    return dict(bounds=bounds, edge=edge, source=path, convention=p.convention, rest=p.rest_frequency, sky=p.sky)


def emission(token, name):
    mat = bpy.data.materials.new(name); mat['frelled_renzogram_legend'] = token
    mat.use_nodes = True; mat.node_tree.nodes.clear()
    e = mat.node_tree.nodes.new('ShaderNodeEmission'); e.name = 'Colour'
    out = mat.node_tree.nodes.new('ShaderNodeOutputMaterial'); mat.node_tree.links.new(e.outputs[0],out.inputs['Surface'])
    return mat


def build(scene, owner, path, bounds, ranges, props):
    model = spectral_model(scene, path, bounds)
    coll = bpy.data.collections.new(owner.name+' Renzo colour bar')
    token = uuid.uuid4().hex; coll['frelled_renzogram_legend'] = token
    coll['frelled_mapping_region'] = owner
    coll['frelled_legend_model'] = json.dumps(model)
    coll['frelled_legend_ranges'] = ranges
    scene.collection.children.link(coll)
    try:
        mesh = bpy.data.meshes.new('Renzo colour bar')
        mesh.from_pydata([(0,0,0),(1,0,0),(1,0,1),(0,0,1)],[],[(0,1,2,3)])
        uv = mesh.uv_layers.new()
        for loop, point in zip(uv.data,[(0,0),(0,1),(1,1),(1,0)]): loop.uv = point
        bar = bpy.data.objects.new(owner.name+' Renzo colour bar',mesh); coll.objects.link(bar)
        bar['frelled_legend_part'] = 'bar'
        mat = emission(token,'Renzo colour bar'); mesh.materials.append(mat)
        image = bpy.data.images.new('Renzo colour bar',width=256,height=1,alpha=True,float_buffer=True)
        image['frelled_renzogram_legend'] = token; image.colorspace_settings.name = 'Non-Color'
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage');tex.name='Ramp';tex.image=image
        tex.interpolation='Linear';tex.extension='EXTEND'
        mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes['Colour'].inputs['Color'])
        textmat = emission(token,'Renzo colour bar labels')
        curve = bpy.data.curves.new('Renzo colour bar ticks','CURVE');curve.dimensions='3D';curve.bevel_resolution=0
        ticks = bpy.data.objects.new(owner.name+' Renzo colour bar ticks',curve);coll.objects.link(ticks)
        ticks['frelled_legend_part']='ticks';curve.materials.append(textmat)
        count = sum(t['major'] for t in model['edge']['ticks'])+1
        for i in range(count):
            curve=bpy.data.curves.new('Renzo colour bar label','FONT')
            ob=bpy.data.objects.new(owner.name+' Renzo colour bar label',curve);coll.objects.link(ob)
            ob['frelled_legend_label']=i;curve.materials.append(textmat)
        for ob in coll.objects:
            ob['frelled_mapping_product']='RENZOGRAM';ob['frelled_mapping_region']=owner
        apply(coll, props)
        for layer in scene.view_layers: layer.update()
        draw(scene,coll,force=True)
        return coll
    except Exception:
        dispose(coll)
        raise


def apply(coll, props):
    appearance=json.dumps([props.palette,list(props.colour),props.colour_range])
    if coll.get('frelled_legend_appearance')==appearance:return
    model=json.loads(coll['frelled_legend_model']);low,high=model['bounds']
    limits=coll['frelled_legend_ranges'][props.colour_range]
    f=np.clip((np.linspace(low[2],high[2],256)-limits[0])/max(limits[1]-limits[0],1e-12),0,1)
    rgba=np.tile([*props.colour,1.],(256,1)) if props.palette=='SINGLE' else palettes.table(props.palette)[np.rint(f*255).astype(int)]
    bar=next(o for o in coll.objects if o.get('frelled_legend_part')=='bar')
    image=bar.data.materials[0].node_tree.nodes['Ramp'].image
    image.pixels.foreach_set(np.asarray(rgba,dtype=np.float32).ravel());image.update();image.pack()
    coll['frelled_legend_appearance']=appearance


def draw(scene, coll, force=False):
    hidden=not visible(scene,coll)
    signature=(scene.frelled.spectral_stretch,legend_typography.signature(scene, coll),hidden)
    if not force and _signatures.get(coll.as_pointer())==signature:return
    model=json.loads(coll['frelled_legend_model']);low,high=model['bounds'];edge=model['edge']
    base=max(high[0]-low[0],high[1]-low[1])*.024
    size=legend_typography.size(scene, coll)
    width=base*.65;x=high[0]+base*1.5;y=low[2]*scene.frelled.spectral_stretch
    height=high[1]-low[1]
    def z(tick):return low[1]+height*(tick['anchor'][2]-low[2])/(high[2]-low[2])
    rotation=Matrix(((1,0,0),(0,0,-1),(0,1,0))).to_quaternion()
    major=[t for t in edge['ticks'] if t['major']]
    for ob in coll.objects:
        part=ob.get('frelled_legend_part')
        if part=='bar':ob.location=(x,y,low[1]);ob.scale=(width,1,height)
        elif part=='ticks':
            ob.data.bevel_depth=base*.05
            axes.write_lines(ob.data,[(Vector((x+width,y,z(t))),Vector((x+width+base*(.5 if t['major'] else .25),y,z(t)))) for t in edge['ticks']])
        else:
            i=ob['frelled_legend_label'];title=i==len(major)
            ob['frelled_legend_is_title']=title
            ob.data.body=edge['title'] if title else major[i]['label']
            ob.data.size=base*size*(.9 if title else 1)
            ob.data.align_x='CENTER' if title else 'LEFT';ob.data.align_y='CENTER'
            gap=base*(.8+.35*size)
            if title:gap+=base*size*(max((len(t['label']) for t in major),default=8)*.63+1)
            ob.location=(x+width+gap,y,(low[1]+high[1])/2 if title else z(major[i]))
            ob.rotation_mode='QUATERNION';ob.rotation_quaternion=rotation @ Quaternion((0,0,1),-np.pi/2) if title else rotation
        for layer in scene.view_layers:
            if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hidden):ob.hide_set(component_visibility.local_hidden(ob, hidden),view_layer=layer)
        component_visibility.render_visibility(scene, ob, hidden)
    legend_typography.place_titles(scene, coll, base)
    _signatures[coll.as_pointer()]=signature


def update(scene):
    for coll in collections(scene):draw(scene,coll)


def refresh_axes(scene):
    """Restore/suppress right-hand labels after legend lifecycle operations."""
    from . import region_axes
    region_axes.update(scene)
    axes.update(scene, force=True)
