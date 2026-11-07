"""Region-owned isosurfaces with live material appearance and visibility."""
from . import component_visibility
import json
import bpy
from . import region_history
from . import palettes, regions, region_axes, isosurface_science as science

MIN_LEVEL_OPACITY = .1  # Legacy AP.cthk default; top level now reaches 1.
FACE_ON_FRACTION = .2


def objects(scene):
    return [ob for ob in scene.objects if ob.get('frelled_mapping_product') == 'ISOSURFACES'
            and 'frelled_isosurface_level' in ob]


def remove(ob):
    mesh = ob.data; materials = list(mesh.materials)
    bpy.data.objects.remove(ob,do_unlink=True)
    if not mesh.users: bpy.data.meshes.remove(mesh)
    for mat in materials:
        if mat and not mat.users: bpy.data.materials.remove(mat)


def remove_owner(owner):
    from . import isosurface_legend
    isosurface_legend.remove_owner(owner)
    for ob in list(bpy.data.objects):
        if ob.get('frelled_mapping_product') == 'ISOSURFACES' and ob.get('frelled_mapping_region') == owner and 'frelled_isosurface_level' in ob:
            remove(ob)


def colour(level, limits, props):
    low, high = limits
    fraction = (level-low)/(high-low) if high > low else .5
    index = round(max(0.,min(1.,fraction))*255)
    return (*props.colour,1.) if props.palette == 'SINGLE' else tuple(palettes.table(props.palette, props.reverse)[index])


def level_opacity(ob):
    count=ob.get('frelled_isosurface_count',0)
    if count>1:
        fraction=ob['frelled_isosurface_index']/(count-1)
    else:
        low,high=ob['frelled_isosurface_range']
        fraction=(ob['frelled_isosurface_level']-low)/(high-low) if high>low else 1.
    return MIN_LEVEL_OPACITY+(1-MIN_LEVEL_OPACITY)*max(0.,min(1.,fraction))


def ensure_edge_shader(mat):
    """Upgrade existing materials in place; Geometry/Incoming gives a live rim."""
    nodes=mat.node_tree.nodes
    if nodes.get('View opacity') is not None:return
    links=mat.node_tree.links
    surface=nodes['Surface']
    previous_alpha=surface.inputs['Alpha'].default_value
    geometry=nodes.new('ShaderNodeNewGeometry');geometry.name='View geometry'
    facing=nodes.new('ShaderNodeVectorMath');facing.name='View normal dot';facing.operation='DOT_PRODUCT'
    links.new(geometry.outputs['Normal'],facing.inputs[0])
    links.new(geometry.outputs['Incoming'],facing.inputs[1])
    absolute=nodes.new('ShaderNodeMath');absolute.name='Absolute facing';absolute.operation='ABSOLUTE'
    links.new(facing.outputs['Value'],absolute.inputs[0])
    rim=nodes.new('ShaderNodeMath');rim.name='Rim factor';rim.operation='SUBTRACT'
    rim.inputs[0].default_value=1.;links.new(absolute.outputs[0],rim.inputs[1])
    weight=nodes.new('ShaderNodeMath');weight.name='Edge falloff';weight.operation='MULTIPLY_ADD'
    links.new(rim.outputs[0],weight.inputs[0])
    weight.inputs[1].default_value=1-FACE_ON_FRACTION
    weight.inputs[2].default_value=FACE_ON_FRACTION
    alpha=nodes.new('ShaderNodeMath');alpha.name='View opacity';alpha.operation='MULTIPLY'
    alpha.inputs[0].default_value=previous_alpha
    links.new(weight.outputs[0],alpha.inputs[1])
    links.new(alpha.outputs[0],surface.inputs['Alpha'])


def configure_opacity(ob, display, maximum, mat=None):
    mat=mat if mat is not None else ob.data.materials[0]
    ensure_edge_shader(mat)
    base=1.
    # The upper level follows "Opacity"; lower levels retain the legacy .1
    # baseline unless the chosen maximum is smaller than that.
    if display == 'TRANSPARENT':
        f=(level_opacity(ob)-MIN_LEVEL_OPACITY)/(1-MIN_LEVEL_OPACITY)
        base=min(MIN_LEVEL_OPACITY,maximum)+(maximum-min(MIN_LEVEL_OPACITY,maximum))*f
    nodes=mat.node_tree.nodes
    nodes['View opacity'].inputs[0].default_value=base
    edge=nodes['Edge falloff']
    edge.inputs[1].default_value=1-FACE_ON_FRACTION if display=='TRANSPARENT' else 0.
    edge.inputs[2].default_value=FACE_ON_FRACTION if display=='TRANSPARENT' else 1.
    rgba=tuple(mat.diffuse_color[:3])+(base,)
    mat.diffuse_color=rgba;ob.color=rgba
    method='BLENDED' if display=='TRANSPARENT' else 'DITHERED'
    if mat.surface_render_method!=method:mat.surface_render_method=method
    ob['frelled_isosurface_display']=display
    ob['frelled_isosurface_max_opacity']=maximum


def clipped(scene,ob):
    return level_opacity(ob)<scene.frelled.clip_alpha


def visible(scene,ob):
    owner=ob.get('frelled_mapping_region')
    hide=(bool(ob.get('frelled_mapping_hidden')) or regions.figure_hidden(owner) or owner is None or
          owner.name not in scene.objects or clipped(scene,ob))
    for layer in scene.view_layers:
        if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide):ob.hide_set(component_visibility.local_hidden(ob, hide),view_layer=layer)
    component_visibility.render_visibility(scene, ob, hide)


def apply(ob, props):
    rgba = colour(ob['frelled_isosurface_level'],ob['frelled_isosurface_range'],props)
    mat = ob.data.materials[0]
    mat.node_tree.nodes['Surface'].inputs['Base Color'].default_value = rgba
    mat.node_tree.nodes['Surface'].inputs['Emission Color'].default_value = rgba
    mat.diffuse_color=rgba;ob.color=rgba
    configure_opacity(ob,props.display,props.iso_opacity)


def appearance(props, context):
    if not context.scene or props != context.scene.frelled_mapping.isosurfaces: return
    owners = set(regions.selected(context))
    for ob in objects(context.scene):
        if ob.get('frelled_mapping_region') in owners: apply(ob,props)
    from . import isosurface_legend
    for coll in isosurface_legend.collections(context.scene):
        if coll.get('frelled_mapping_region') in owners: isosurface_legend.apply(coll,props)


def update(scene):
    stretch = scene.frelled.spectral_stretch
    products=objects(scene)
    if any('frelled_isosurface_count' not in ob for ob in products):
        owners={ob.get('frelled_mapping_region') for ob in products}
        for owner in owners:
            members=sorted((ob for ob in products if ob.get('frelled_mapping_region')==owner),
                           key=lambda ob:ob['frelled_isosurface_level'])
            for index,ob in enumerate(members):
                ob['frelled_isosurface_index']=index
                ob['frelled_isosurface_count']=len(members)
    for ob in products:
        if ob.scale.y != stretch: ob.scale.y = stretch
        if ob.data.materials and ob.data.materials[0].node_tree.nodes.get('View opacity') is None:
            # Saved first-generation isosurfaces have a constant-alpha shader.
            configure_opacity(ob,scene.frelled_mapping.isosurfaces.display,
                              scene.frelled_mapping.isosurfaces.iso_opacity)
        visible(scene,ob)
    from . import isosurface_legend
    isosurface_legend.update(scene)


def clip_changed(scene):
    from . import renzogram_legend
    if not objects(scene):return
    update(scene)
    renzogram_legend.update(scene)
    renzogram_legend.refresh_axes(scene)


def build(scene,owner,level,vertices,faces,limits,stats,staged,index,count):
    mesh = bpy.data.meshes.new(owner.name+' Iso mesh')
    mesh.from_pydata(vertices.tolist(),[],faces.tolist()); mesh.update()
    for polygon in mesh.polygons: polygon.use_smooth = True
    ob = bpy.data.objects.new(owner.name+f' Iso {level:.6g}',mesh)
    staged.append(ob); scene.collection.objects.link(ob)
    ob['frelled_mapping_product'] = 'ISOSURFACES'
    ob['frelled_mapping_region'] = owner
    ob['frelled_isosurface_level'] = level
    ob['frelled_isosurface_range'] = list(limits)
    ob['frelled_isosurface_index'] = index
    ob['frelled_isosurface_count'] = count
    ob['frelled_isosurface_stats'] = json.dumps(stats)
    ob.scale.y = scene.frelled.spectral_stretch
    mat = bpy.data.materials.new(owner.name+f' Iso {level:.6g}')
    mesh.materials.append(mat)
    mat.use_nodes=True; mat.use_transparent_shadow=False
    mat.node_tree.nodes.clear()
    surface=mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled'); surface.name='Surface'
    surface.inputs['Roughness'].default_value=.7
    surface.inputs['Emission Strength'].default_value=.35
    output=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(surface.outputs['BSDF'],output.inputs['Surface'])
    apply(ob,scene.frelled_mapping.isosurfaces)
    return ob


@region_history.map_operation('ISOSURFACES')
def generate(context):
    from .mapping import check_mesh_budget
    from . import isosurface_legend, renzogram_legend
    scene=context.scene; owners=regions.selected(context)
    if not owners: raise ValueError('Select one or more regions first.')
    path=scene.frelled_analysis.filepath.strip()
    if not path: raise ValueError('Select an Analysis FITS file first.')
    context.view_layer.update()
    props=scene.frelled_mapping.isosurfaces
    staged=[]; legends=[]; reports=[]
    try:
        for owner in owners:
            result=science.extract(bpy.path.abspath(path),region_axes.bounds(scene,owner),props,check_mesh_budget)
            surf=result['surfaces']; limits=(surf[0][0],surf[-1][0])
            stats={k:result[k] for k in ('minimum','maximum','units','vertices')}
            for index,(level,vertices,faces) in enumerate(surf):
                build(scene,owner,level,vertices,faces,limits,stats,staged,index,len(surf))
            legends.append(isosurface_legend.build(scene,owner,result,props))
            reports.append(f'{owner.name}: {len(surf)} level(s), {result["vertices"]:,} vertices')
    except Exception:
        for ob in staged: remove(ob)
        for coll in legends: isosurface_legend.dispose(coll)
        raise
    for ob in objects(scene):
        if ob not in staged and ob.get('frelled_mapping_region') in owners: remove(ob)
    for coll in isosurface_legend.collections(scene):
        if coll not in legends and coll.get('frelled_mapping_region') in owners: isosurface_legend.dispose(coll)
    for owner in owners: regions.display(owner,'WIRE')
    scene.frelled_mapping.status='Isosurfaces: '+'. '.join(reports)
    update(scene); renzogram_legend.update(scene); renzogram_legend.refresh_axes(scene)
    return len(owners)


def action(context,action):
    from . import isosurface_legend, renzogram_legend
    owners=set(regions.selected(context))
    if not owners: raise ValueError('Select one or more regions first.')
    if action == 'GENERATE': return generate(context)
    targets=[ob for ob in objects(context.scene) if ob.get('frelled_mapping_region') in owners]
    legends=[c for c in isosurface_legend.collections(context.scene) if c.get('frelled_mapping_region') in owners]
    if action == 'DELETE':
        for ob in targets: remove(ob)
        for coll in legends: isosurface_legend.dispose(coll)
    elif action == 'SELECT':
        for ob in context.selected_objects:
            if ob not in owners: ob.select_set(False)
        for ob in targets: ob['frelled_mapping_hidden']=False
        for coll in legends: coll['frelled_mapping_hidden']=False
        update(context.scene)
        for ob in targets:
            ob.select_set(True); context.view_layer.objects.active=ob
        for coll in legends:
            for ob in coll.objects: ob.select_set(True)
    elif action == 'VISIBILITY':
        hide=bool(targets) and all(not ob.get('frelled_mapping_hidden',False) for ob in targets)
        for ob in targets: ob['frelled_mapping_hidden']=hide
        for coll in legends: coll['frelled_mapping_hidden']=hide
        update(context.scene)
    renzogram_legend.update(context.scene)
    renzogram_legend.refresh_axes(context.scene)
    return len(targets)


def statistics(context):
    lines=[]
    for owner in regions.selected(context):
        ob=next((o for o in objects(context.scene) if o.get('frelled_mapping_region') == owner),None)
        if ob:
            stats=json.loads(ob['frelled_isosurface_stats'])
            lines.append(f'{owner.name}: actual data range {stats["minimum"]:.6g} to {stats["maximum"]:.6g} {stats["units"]}')
    return lines or ['Actual range: available after generation.']
