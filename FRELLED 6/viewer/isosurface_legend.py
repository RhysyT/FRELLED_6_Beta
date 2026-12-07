"""Per-region data-level colour bars for visible isosurfaces."""
from . import component_visibility
import json
import uuid
import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from . import axes, palettes

from . import legend_typography

_signatures={}


def collections(scene):
    return [c for c in scene.collection.children if c.get('frelled_isosurface_legend')]


def visible(scene,coll):
    from . import isosurfaces, regions
    owner=coll.get('frelled_mapping_region')
    return (owner is not None and owner.name in scene.objects and
            not regions.figure_hidden(owner) and not component_visibility.slice_hidden(owner) and
            not coll.get('frelled_mapping_hidden',False) and
            any(o.get('frelled_mapping_region') == owner and
                o.get('frelled_mapping_product') == 'ISOSURFACES' and
                'frelled_isosurface_level' in o and not o.get('frelled_mapping_hidden',False) and
                not isosurfaces.clipped(scene,o)
                for o in scene.objects))


def replaces(scene,owner):
    return any(c.get('frelled_mapping_region') == owner and visible(scene,c) for c in collections(scene))


def any_visible(scene):
    return any(visible(scene,c) for c in collections(scene))


def dispose(coll):
    token=coll['frelled_isosurface_legend'];_signatures.pop(coll.as_pointer(),None)
    for ob in list(coll.objects):
        data=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
        if data and not data.users:
            (bpy.data.meshes if isinstance(data,bpy.types.Mesh) else bpy.data.curves).remove(data)
    bpy.data.collections.remove(coll)
    for mat in list(bpy.data.materials):
        if mat.get('frelled_isosurface_legend') == token and not mat.users:bpy.data.materials.remove(mat)
    for image in list(bpy.data.images):
        if image.get('frelled_isosurface_legend') == token and not image.users:bpy.data.images.remove(image)


def remove_owner(owner):
    for coll in list(bpy.data.collections):
        if coll.get('frelled_isosurface_legend') and coll.get('frelled_mapping_region') == owner:dispose(coll)


def emission(token,name):
    mat=bpy.data.materials.new(name);mat['frelled_isosurface_legend']=token
    mat.use_nodes=True;mat.node_tree.nodes.clear()
    e=mat.node_tree.nodes.new('ShaderNodeEmission');e.name='Colour'
    out=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(e.outputs[0],out.inputs['Surface'])
    return mat


def build(scene,owner,result,props):
    coll=bpy.data.collections.new(owner.name+' Iso colour bar')
    token=uuid.uuid4().hex;coll['frelled_isosurface_legend']=token
    coll['frelled_mapping_region']=owner
    coll['frelled_legend_bounds']=[result['low'],result['high']]
    levels=[surface[0] for surface in result['surfaces']]
    coll['frelled_legend_levels']=levels
    coll['frelled_legend_units']=result['units']
    scene.collection.children.link(coll)
    try:
        mesh=bpy.data.meshes.new('Iso colour bar')
        mesh.from_pydata([(0,0,0),(1,0,0),(1,0,1),(0,0,1)],[],[(0,1,2,3)])
        uv=mesh.uv_layers.new()
        for loop,point in zip(uv.data,[(0,0),(0,1),(1,1),(1,0)]):loop.uv=point
        bar=bpy.data.objects.new(owner.name+' Iso colour bar',mesh);coll.objects.link(bar)
        bar['frelled_legend_part']='bar'
        mat=emission(token,'Iso colour bar');mesh.materials.append(mat)
        image=bpy.data.images.new('Iso colour bar',width=256,height=1,alpha=True,float_buffer=True)
        image['frelled_isosurface_legend']=token;image.colorspace_settings.name='Non-Color'
        tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.name='Ramp';tex.image=image
        tex.interpolation='Linear';tex.extension='EXTEND'
        mat.node_tree.links.new(tex.outputs['Color'],mat.node_tree.nodes['Colour'].inputs['Color'])
        textmat=emission(token,'Iso colour bar labels')
        curve=bpy.data.curves.new('Iso colour bar ticks','CURVE');curve.dimensions='3D'
        ticks=bpy.data.objects.new(owner.name+' Iso colour bar ticks',curve);coll.objects.link(ticks)
        ticks['frelled_legend_part']='ticks';curve.materials.append(textmat)
        # Annotate every level for small sets; sample crowded bars uniformly.
        selected=levels if len(levels)<=8 else [levels[i] for i in np.linspace(0,len(levels)-1,6).astype(int)]
        coll['frelled_legend_labels']=selected
        for i in range(len(selected)+1):
            curve=bpy.data.curves.new('Iso colour bar label','FONT')
            ob=bpy.data.objects.new(owner.name+' Iso colour bar label',curve);coll.objects.link(ob)
            ob['frelled_legend_label']=i;curve.materials.append(textmat)
        for ob in coll.objects:
            ob['frelled_mapping_product']='ISOSURFACES';ob['frelled_mapping_region']=owner
        apply(coll,props)
        for layer in scene.view_layers:layer.update()
        draw(scene,coll,force=True)
        return coll
    except Exception:
        dispose(coll);raise


def apply(coll,props):
    signature=json.dumps([props.palette,list(props.colour),props.reverse])
    if coll.get('frelled_legend_appearance')==signature:return
    single=len(coll['frelled_legend_levels'])==1
    rgba=(np.tile([*props.colour,1.],(256,1)) if props.palette=='SINGLE' else
          np.tile(palettes.table(props.palette,props.reverse)[128],(256,1)) if single else palettes.table(props.palette,props.reverse))
    bar=next(o for o in coll.objects if o.get('frelled_legend_part')=='bar')
    image=bar.data.materials[0].node_tree.nodes['Ramp'].image
    image.pixels.foreach_set(np.asarray(rgba,dtype=np.float32).ravel());image.update();image.pack()
    coll['frelled_legend_appearance']=signature


def draw(scene,coll,force=False):
    hidden=not visible(scene,coll)
    signature=(scene.frelled.spectral_stretch,legend_typography.signature(scene, coll),hidden)
    if not force and _signatures.get(coll.as_pointer())==signature:return
    low,high=coll['frelled_legend_bounds'];levels=coll['frelled_legend_levels'];labels=coll['frelled_legend_labels']
    base=max(high[0]-low[0],high[1]-low[1])*.024;size=legend_typography.size(scene, coll)
    width=base*.65;x=high[0]+base*1.5;y=low[2]*scene.frelled.spectral_stretch
    height=high[1]-low[1]
    def z(value):return low[1]+height*((value-levels[0])/(levels[-1]-levels[0]) if levels[-1]>levels[0] else .5)
    rotation=Matrix(((1,0,0),(0,0,-1),(0,1,0))).to_quaternion()
    for ob in coll.objects:
        part=ob.get('frelled_legend_part')
        if part=='bar':ob.location=(x,y,low[1]);ob.scale=(width,1,height)
        elif part=='ticks':
            ob.data.bevel_depth=base*.05
            axes.write_lines(ob.data,[(Vector((x+width,y,z(v))),Vector((x+width+base*.5,y,z(v)))) for v in labels])
        else:
            i=ob['frelled_legend_label'];title=i==len(labels)
            ob['frelled_legend_is_title']=title
            ob.data.body=('Data level'+(' ('+coll['frelled_legend_units']+')' if coll['frelled_legend_units'] else '')) if title else f'{labels[i]:.6g}'
            ob.data.size=base*size*(.9 if title else 1)
            ob.data.align_x='CENTER' if title else 'LEFT';ob.data.align_y='CENTER'
            gap=base*(.8+.35*size)
            if title:gap+=base*size*(max((len(f'{v:.6g}') for v in labels),default=8)*.63+1)
            ob.location=(x+width+gap,y,(low[1]+high[1])/2 if title else z(labels[i]))
            ob.rotation_mode='QUATERNION';ob.rotation_quaternion=rotation @ Quaternion((0,0,1),-np.pi/2) if title else rotation
        for layer in scene.view_layers:
            if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hidden):ob.hide_set(component_visibility.local_hidden(ob, hidden),view_layer=layer)
        component_visibility.render_visibility(scene, ob, hidden)
    legend_typography.place_titles(scene, coll, base)
    _signatures[coll.as_pointer()]=signature


def update(scene):
    for coll in collections(scene):draw(scene,coll)
