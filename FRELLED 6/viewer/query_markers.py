"""Region-owned Blender markers for NED and SIMBAD TAP rows."""
from . import component_visibility
from math import cos, pi, sin

import bpy
import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units as u

from . import coordinates, navigation, navigation_coordinates, query_footprint, region_axes, regions, survey_science

SHAPES = ('SPHERE', 'CUBE', 'BOX', 'CIRCLE')
MAX_OBJECTS_PER_FIELD = 1000


def collections(scene):
    return [coll for coll in scene.collection.children if coll.get('frelled_query_objects')]


def targets(scene, owners):
    if owners:
        return [coll for coll in collections(scene) if coll.get('frelled_query_region') in owners]
    return [coll for coll in collections(scene) if coll.get('frelled_query_cursor')]


def remove(coll):
    materials={mat for ob in coll.objects for mat in ob.data.materials if mat and mat.get('frelled_query_material')}
    for ob in list(coll.objects):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if data and data.users == 0:
            if isinstance(data, bpy.types.Mesh): bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Curve): bpy.data.curves.remove(data)
    for scene in bpy.data.scenes:
        if any(child == coll for child in scene.collection.children): scene.collection.children.unlink(coll)
    if coll.users == 0: bpy.data.collections.remove(coll)
    for mat in materials:
        if mat.users == 0: bpy.data.materials.remove(mat)


def shape_data(shape):
    if shape == 'CUBE':
        vertices = [(x,y,z) for x in (-.5,.5) for y in (-.5,.5) for z in (-.5,.5)]
        faces = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        mesh = bpy.data.meshes.new('Catalogue cube'); mesh.from_pydata(vertices, [], faces); mesh.update()
        return mesh
    if shape == 'SPHERE':
        vertices = [(0,0,.5)]
        for j in range(1,7):
            theta = pi*j/7
            vertices.extend((.5*sin(theta)*cos(2*pi*i/12),.5*sin(theta)*sin(2*pi*i/12),.5*cos(theta)) for i in range(12))
        vertices.append((0,0,-.5)); faces = []
        faces.extend((0,1+i,1+(i+1)%12) for i in range(12))
        for j in range(5):
            for i in range(12):
                a=1+j*12+i; b=1+j*12+(i+1)%12
                faces.append((a,a+12,b+12,b))
        faces.extend((73,61+(i+1)%12,61+i) for i in range(12))
        mesh = bpy.data.meshes.new('Catalogue sphere'); mesh.from_pydata(vertices, [], faces); mesh.update()
        return mesh
    curve = bpy.data.curves.new('Catalogue '+shape.lower(), 'CURVE')
    curve.dimensions = '3D'; curve.bevel_depth = .012; curve.resolution_u = 1; curve.bevel_resolution = 2
    if shape == 'CIRCLE':
        segments = [[(.5*cos(2*pi*i/32),0,.5*sin(2*pi*i/32)) for i in range(32)]]
    else:
        points = [(x,y,z) for x in (-.5,.5) for y in (-.5,.5) for z in (-.5,.5)]
        segments = [[points[a],points[b]] for a in range(8) for b in range(a+1,8)
                    if sum(points[a][i] != points[b][i] for i in range(3)) == 1]
    for segment in segments:
        spline=curve.splines.new('POLY'); spline.points.add(len(segment)-1)
        for point,co in zip(spline.points,segment): point.co=(*co,1)
        spline.use_cyclic_u = shape == 'CIRCLE'
    return curve


def material(colour):
    mat = bpy.data.materials.new('Catalogue marker colour')
    mat['frelled_query_material'] = True; mat.use_nodes = True
    nodes=mat.node_tree.nodes; nodes.clear()
    emission=nodes.new('ShaderNodeEmission'); output=nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
    rgba=(*colour,1.); emission.inputs['Color'].default_value=rgba; mat.diffuse_color=rgba
    return mat


def update(scene, coll):
    if 'frelled_query_combined_rows' in coll:
        from . import query_combined
        return query_combined.update(scene, coll)
    owner=coll.get('frelled_query_region')
    orphan='frelled_query_region' in coll and (owner is None or owner.name not in scene.objects)
    coll['frelled_query_projection']=scene.get('frelled_projection','XY')
    marker_size=float(coll.get('frelled_query_marker_size',3))
    text_size=float(coll.get('frelled_query_text_size',2))
    position=coll.get('frelled_query_label_position','RIGHT')
    older_labels=int(coll.get('frelled_query_version',1))<2
    gap=max(.1,marker_size*.1)
    offset=marker_size/2+gap
    colour=coll.get('frelled_query_colour')
    if colour is not None:
        rgba=(*colour,1.)
        materials={mat for ob in coll.objects for mat in ob.data.materials
                   if mat and mat.get('frelled_query_material')}
        for mat in materials:
            if tuple(mat.diffuse_color) != rgba: mat.diffuse_color=rgba
            for node in mat.node_tree.nodes:
                if node.type == 'EMISSION' and tuple(node.inputs['Color'].default_value) != rgba:
                    node.inputs['Color'].default_value=rgba
    for ob in coll.objects:
        pixel=ob.get('frelled_query_pixels')
        if pixel is not None:
            ob.location=navigation.to_world(scene,pixel)
            if ob.get('frelled_query_label'):
                if older_labels:
                    for prefix in ('NED: ','SIMBAD: '):
                        if ob.data.body.startswith(prefix):
                            ob.data.body=ob.data.body[len(prefix):]
                            break
                ob.data.size=text_size
                if position == 'LEFT':
                    ob.data.align_x='RIGHT'; ob.data.align_y='CENTER'; ob.location.x-=offset
                elif position == 'ABOVE':
                    ob.data.align_x='CENTER'; ob.data.align_y='BOTTOM'; ob.location.z+=offset
                elif position == 'BELOW':
                    ob.data.align_x='CENTER'; ob.data.align_y='TOP'; ob.location.z-=offset
                else:
                    ob.data.align_x='LEFT'; ob.data.align_y='CENTER'; ob.location.x+=offset
            elif ob.get('frelled_query_marker'):
                ob.scale=(marker_size,)*3
        hide=(orphan or regions.figure_hidden(owner) or bool(coll.get('frelled_query_labels_hidden') if ob.get('frelled_query_label')
                            else coll.get('frelled_query_hidden')))
        hide = hide or (bool(ob.get('frelled_query_suppressed')) and not coll.get('frelled_query_reveal_suppressed'))
        ob.hide_set(component_visibility.local_hidden(ob, hide)); component_visibility.render_visibility(scene, ob, hide)
    coll['frelled_query_version']=2


def update_all(scene):
    for coll in collections(scene): update(scene,coll)


def appearance(context, **changes):
    for coll in targets(context.scene,regions.selected(context)):
        for key,value in changes.items():
            coll['frelled_query_'+key]=value
        update(context.scene,coll)


def sync_orphans(scene):
    for coll in collections(scene):
        owner=coll.get('frelled_query_region')
        missing='frelled_query_region' in coll and (owner is None or owner.name not in scene.objects)
        if missing != bool(coll.get('frelled_query_orphaned')):
            coll['frelled_query_orphaned']=missing
            update(scene,coll)


def sync_projection(scene):
    projection=scene.get('frelled_projection','XY')
    for coll in collections(scene):
        if coll.get('frelled_query_projection') != projection: update(scene,coll)


def remove_owner(owner):
    for scene in bpy.data.scenes:
        for coll in collections(scene):
            if coll.get('frelled_query_region') == owner: remove(coll)


def position(scene, row, owner, bounds, sky_wcs, source):
    sky=SkyCoord(row['ra']*u.deg,row['dec']*u.deg,frame='icrs')
    x,y=sky_wcs.world_to_pixel(sky)
    if not np.isfinite([x,y]).all(): raise ValueError('Catalogue sky position cannot be mapped onto the Analysis FITS.')
    if row['redshift'] is None:
        z=(bounds[0][2]+bounds[1][2])/2-.5 if owner else navigation.cursor_pixels(scene)[2]
    else:
        spectral=navigation_coordinates.from_redshift(source,row['redshift'])
        pixels=source.spectral_pixels([spectral])
        if pixels is None:
            guess=(bounds[0][2]+bounds[1][2])/2-.5 if owner else navigation.cursor_pixels(scene)[2]
            return navigation_coordinates.inverse(source,[row['ra'],row['dec'],spectral],[x,y,guess])
        z=float(pixels[0])
    if not np.isfinite(z): raise ValueError('Catalogue spectral position cannot be mapped onto the Analysis FITS.')
    return (float(x),float(y),float(z))


def build(scene, owner, bounds, rows, sky_wcs, source, appearance, object_mode=None):
    coll=bpy.data.collections.new((owner.name if owner else '3D cursor')+' catalogue objects')
    coll['frelled_query_objects']=True
    if rows and rows[0].get('result_id'): coll['frelled_catalogue_session']=rows[0]['result_id']
    coll['frelled_query_version']=2
    if owner: coll['frelled_query_region']=owner
    else: coll['frelled_query_cursor']=True
    coll['frelled_query_marker_size']=appearance['marker_size']
    coll['frelled_query_text_size']=appearance['text_size']
    coll['frelled_query_shape']=appearance['marker']
    coll['frelled_query_colour']=appearance['colour']
    coll['frelled_query_label_position']=appearance.get('label_position','RIGHT')
    scene.collection.children.link(coll)
    if object_mode == 'COMBINED':
        from . import query_combined
        try:
            return query_combined.build(scene, coll, owner, bounds, rows, sky_wcs, source, appearance)
        except Exception:
            remove(coll)
            raise
    geometry=shape_data(appearance['marker']) if rows else None
    mat=material(appearance['colour']) if rows else None
    if geometry: geometry.materials.append(mat)
    try:
        for row in rows:
            pixel=position(scene,row,owner,bounds,sky_wcs,source)
            label=row['name']
            marker=bpy.data.objects.new(label+' marker',geometry)
            coll.objects.link(marker)
            marker['frelled_query_marker']=True; marker['frelled_query_pixels']=list(pixel)
            marker['frelled_query_provider']=row['provider']; marker['frelled_query_name']=row['name']
            marker['frelled_query_type']=row['object_type']
            marker['frelled_query_ra']=row['ra']; marker['frelled_query_dec']=row['dec']
            marker['frelled_query_catalogue_id']=str(row.get('catalogue_id',''))
            marker['frelled_query_row_key']=row.get('row_key','')
            marker['frelled_query_aliases']=row.get('aliases','')
            marker['frelled_query_redshift_known']=row['redshift'] is not None
            if row['redshift'] is not None: marker['frelled_query_redshift']=row['redshift']
            font=bpy.data.curves.new(label+' name','FONT'); font.body=label
            font.size=appearance['text_size']; font.materials.append(mat)
            text=bpy.data.objects.new(label+' label',font); coll.objects.link(text)
            text['frelled_query_label']=True; text['frelled_query_pixels']=list(pixel)
            text['frelled_query_row_key']=row.get('row_key','')
            text.rotation_euler[0]=pi/2
        update(scene,coll)
        return coll
    except Exception:
        remove(coll)
        if geometry and geometry.users == 0:
            if isinstance(geometry,bpy.types.Mesh): bpy.data.meshes.remove(geometry)
            else: bpy.data.curves.remove(geometry)
        if mat and mat.users == 0: bpy.data.materials.remove(mat)
        raise


def object_count(coll):
    # Count actual Blender marker objects, excluding their name labels.
    return sum(bool(ob.get('frelled_query_marker') or ob.get('frelled_query_combined')) for ob in coll.objects)


def commit(scene, entries, results, appearance, object_mode=None):
    if len(entries) != len(results): raise ValueError('Incomplete catalogue results.')
    if any(owner is None for owner,_,_ in entries):
        raise ValueError('Cursor queries cannot create markers. Select a region first.')
    path=bpy.path.abspath(scene.frelled_analysis.filepath)
    sky_wcs,_=survey_science.celestial(path)
    results=[query_footprint.filter_rows(rows,field,sky_wcs)
             for (_,_,field),rows in zip(entries,results)]
    from . import safety_limits
    owners = {owner for owner, _, _ in entries}
    prior = sum(object_count(coll) for coll in targets(scene, owners))
    safety_limits.check_objects(scene, 'marker_objects', prior + sum(map(len, results)), object_mode)
    source=coordinates.Source(path,scene.frelled_analysis.rest_frequency,
        'DEFAULT' if scene.frelled_analysis.convention == 'PIXELS' else scene.frelled_analysis.convention,'ICRS')
    if source.spec_wcs is None: raise ValueError('Analysis FITS needs a spectral WCS to position catalogue objects.')
    staged=[]
    try:
        for (owner,bounds,_),rows in zip(entries,results):
            if rows: staged.append(build(scene,owner,bounds,rows,sky_wcs,source,appearance,object_mode))
    except Exception:
        for coll in staged: remove(coll)
        raise
    return sum(map(len,results))


def action(context, name):
    scene=context.scene; selected=regions.selected(context)
    found=targets(scene,selected)
    if name == 'DELETE':
        for coll in found: remove(coll)
    elif name in ('MARKERS','LABELS'):
        key='frelled_query_hidden' if name == 'MARKERS' else 'frelled_query_labels_hidden'
        hide=bool(found) and all(not coll.get(key) for coll in found)
        for coll in found: coll[key]=hide; update(scene,coll)
    return len(found)
