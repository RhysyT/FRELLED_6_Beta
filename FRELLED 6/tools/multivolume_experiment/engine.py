"""Disposable three-backend experiment; production viewer source is read-only."""
from pathlib import Path
from types import SimpleNamespace
from array import array
import sys,json,time,math
import bpy,numpy as np
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'work/viewer-checks/multivolume-step1';sys.path.insert(0,str(ROOT))
from viewer import geometry,display_parameters,shader_transfer,transfer,palettes,runtime
METHODS=('separate','interleaved','shared')
SCHEMES=('hot','cold','viridis','jet','plasma','green','Spectral','cyan')

def props(v,mode):
    return SimpleNamespace(scheme=SCHEMES[v],base_colour=(1,1,1),brightness=0.,contrast=1.,opacity=.12 if mode=='3D' else .75,clip_alpha=0.,affect_transparency=True,velocity_enabled=False,velocity_scheme='jet',log_scale=False,colour_log=False,independent_colours=False,low=0.,high=1.,clow=0.,chigh=1.)

def update(group,p,settings):
    a,b=transfer.coordinates(settings,p.low,p.high,p.log_scale)
    clog=p.colour_log if p.independent_colours else p.log_scale
    c,d=transfer.coordinates(settings,p.clow if p.independent_colours else p.low,p.chigh if p.independent_colours else p.high,clog)
    shader_transfer.configure(group,settings,p.log_scale,clog)
    geometry.set_palette(group,'experiment',p.scheme)
    display_parameters.update(group,[a,b,c,d,p.opacity,p.clip_alpha,p.contrast,.5+p.brightness,*p.base_colour,float(p.affect_transparency),float(p.scheme!='GREY'),0,100,0])

def appearance(v,p,settings):
    group=geometry.appearance_group('experiment',p)
    group.name=f'Volume {v+1} appearance'
    group.interface.new_socket(name='Colour',in_out='OUTPUT',socket_type='NodeSocketColor')
    group.interface.new_socket(name='Alpha',in_out='OUTPUT',socket_type='NodeSocketFloat')
    nodes,links=group.nodes,group.links
    out=next(n for n in nodes if n.type=='GROUP_OUTPUT');emission=next(n for n in nodes if n.type=='EMISSION');mix=next(n for n in nodes if n.type=='MIX_SHADER')
    links.new(nodes['Base colour'].outputs[0],emission.inputs['Color'])
    links.new(nodes['Base colour'].outputs[0],out.inputs['Colour']);links.new(mix.inputs[0].links[0].from_socket,out.inputs['Alpha'])
    # Keep conversion nodes for live log switches. Disconnect velocity from all
    # outputs and remove its unused lookup; Eevee prunes remaining dead math.
    nodes.remove(nodes['Velocity palette']);nodes.remove(nodes['Velocity colour'])
    update(group,p,settings)
    return group

def math_node(nodes,links,kind,*args):
    n=nodes.new('ShaderNodeMath');n.operation=kind
    for i,v in enumerate(args):
        if isinstance(v,(int,float)):n.inputs[i].default_value=v
        else:links.new(v,n.inputs[i])
    return n.outputs[0]

def combined_material(images,groups):
    m=bpy.data.materials.new('Shared slice');m.use_nodes=True;m.surface_render_method='BLENDED';m.use_transparency_overlap=True;m.use_backface_culling=False;m.use_transparent_shadow=False
    nodes,links=m.node_tree.nodes,m.node_tree.links;nodes.clear();uv=nodes.new('ShaderNodeUVMap');uv.uv_map='SliceUV'
    premult=None;alpha=None
    for v in reversed(range(len(images))):
        tex=nodes.new('ShaderNodeTexImage');tex.name=f'Source {v}';tex.image=images[v];tex.interpolation='Closest';tex.extension='CLIP';links.new(uv.outputs[0],tex.inputs[0])
        g=nodes.new('ShaderNodeGroup');g.node_tree=groups[v];links.new(tex.outputs['Color'],g.inputs['Scalar'])
        blend=nodes.new('ShaderNodeMixRGB');blend.blend_type='MIX';links.new(g.outputs['Alpha'],blend.inputs[0]);blend.inputs[1].default_value=(0,0,0,1)
        if premult:links.new(premult,blend.inputs[1])
        links.new(g.outputs['Colour'],blend.inputs[2]);premult=blend.outputs[0]
        if alpha:alpha=math_node(nodes,links,'ADD',g.outputs['Alpha'],math_node(nodes,links,'MULTIPLY',alpha,math_node(nodes,links,'SUBTRACT',1,g.outputs['Alpha'])))
        else:alpha=g.outputs['Alpha']
    rgb=nodes.new('ShaderNodeVectorMath');rgb.operation='SCALE';links.new(premult,rgb.inputs[0]);links.new(math_node(nodes,links,'DIVIDE',1,math_node(nodes,links,'MAXIMUM',alpha,1e-8)),rgb.inputs[3])
    emission=nodes.new('ShaderNodeEmission');links.new(rgb.outputs[0],emission.inputs[0]);transparent=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader');links.new(alpha,mix.inputs[0]);links.new(transparent.outputs[0],mix.inputs[1]);links.new(emission.outputs[0],mix.inputs[2]);out=nodes.new('ShaderNodeOutputMaterial');links.new(mix.outputs[0],out.inputs[0]);return m

def clear():
    for kind in ('objects','meshes','materials','node_groups','images','cameras'):
        coll=getattr(bpy.data,kind)
        for item in list(coll):coll.remove(item,do_unlink=True)
    geometry.clear_image_lookup()

def image(path,pool):
    if path not in pool:
        im=bpy.data.images.load(path,check_existing=False);im.colorspace_settings.name='Non-Color';im.use_half_precision=False;im.alpha_mode='NONE';pool[path]=im
    return pool[path]

def build(method,count,mode,fixtures=None,clear_scene=True):
    if clear_scene:clear()
    scene=bpy.context.scene;runtime.configure_render_defaults(scene)
    scene.render.engine='BLENDER_EEVEE';scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.world.color=(0,0,0);scene.world.use_nodes=True;scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(0,0,0,1)
    fixtures=fixtures or json.loads((OUT/'fixtures.json').read_text())
    start=time.perf_counter();state=dict(method=method,count=count,mode=mode,fixtures=fixtures[:count],groups=[],props=[],objects=[],records={},pool={},frame=49,projection=None,negative=None)
    for v,record in enumerate(fixtures[:count]):
        p=props(v,mode)
        for name,value in record.get('appearance',{}).items():setattr(p,name,value)
        g=appearance(v,p,record['manifest']['settings']);state['groups'].append(g);state['props'].append(p)
    for axis in ('XY','XZ','ZY'):
        indices=list(range(100)) if mode=='3D' else [49]
        batches=[[v] for v in range(count)] if method=='separate' else [list(range(count))]
        for batch in batches:
            records=[];verts=[];materials=[]
            for i in indices:
                if method=='shared':
                    ims=[image(fixtures[v]['manifest']['projections'][axis][i],state['pool']) for v in batch]
                    mat=combined_material(ims,state['groups']);records.append((i,0,mat));materials.append(mat);verts.extend(geometry.vertices(axis,i,[100]*3))
                else:
                    for v in reversed(batch):
                        im=image(fixtures[v]['manifest']['projections'][axis][i],state['pool']);mat=geometry.material(None,'experiment',state['groups'][v],i,image=im)
                        records.append((i,v,mat));materials.append(mat);verts.extend(geometry.vertices(axis,i,[100]*3))
            mesh=bpy.data.meshes.new('Stack');mesh.from_pydata(verts,[],[(i*4,i*4+1,i*4+2,i*4+3) for i in range(len(records))]);uv=mesh.uv_layers.new(name='SliceUV');uv.data.foreach_set('uv',array('f',[c for _ in records for pair in geometry.UVS for c in pair]))
            for i,mat in enumerate(materials):mesh.materials.append(mat);mesh.polygons[i].material_index=i
            ob=bpy.data.objects.new(f'{method} {axis} {batch}',mesh);scene.collection.objects.link(ob);ob['axis']=axis;ob['batch']=batch;ob['negative']=False;state['objects'].append(ob);state['records'][ob.name]=records
    bpy.context.view_layer.update()
    for im in list(bpy.data.images):
        if im.users==0 and im not in state['pool'].values():bpy.data.images.remove(im)
    state['construction_seconds']=time.perf_counter()-start
    choose(state,'XY',False)
    return state

def choose(state,axis,negative):
    for ob in state['objects']:
        visible=ob['axis']==axis
        if ob.hide_get()==visible:ob.hide_set(not visible)
        if ob.hide_render==visible:ob.hide_render=not visible
        if visible and bool(ob['negative'])!=negative:
            records=state['records'][ob.name]
            order=sorted(range(len(records)),key=lambda i:((-records[i][0] if negative else records[i][0]),-records[i][1]))
            ob.data.materials.clear()
            inverse=[0]*len(order)
            for j,i in enumerate(order):ob.data.materials.append(records[i][2]);inverse[i]=j
            ob.data.polygons.foreach_set('material_index',array('i',inverse));ob.data.update();ob['negative']=negative
    state['projection']=axis;state['negative']=negative
    if state['mode']=='2D':set_frame(state,state['frame'])

def set_frame(state,index):
    if state['mode']!='2D':return
    for ob in state['objects']:
        axis=ob['axis']
        if axis!=state['projection'] or ob.get('frame')==index:continue
        ob.location[geometry.AXES[axis]]=index-49
        for depth,v,mat in state['records'][ob.name]:
            if state['method']=='shared':
                for j in range(state['count']):mat.node_tree.nodes[f'Source {j}'].image=image(state['fixtures'][j]['manifest']['projections'][axis][index],state['pool'])
            else:next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE').image=image(state['fixtures'][v]['manifest']['projections'][axis][index],state['pool'])
        ob['frame']=index
    state['frame']=index

def orientation(axis,sign=1):
    normal=Vector((0,0,0));normal[geometry.AXES[axis]]=sign
    up=Vector((0,1,0)) if axis=='XZ' else Vector((0,0,1));right=up.cross(normal)
    return Matrix((right,up,normal)).transposed().to_quaternion()

def camera(state,axis,sign=1):
    scene=bpy.context.scene
    if not scene.camera or scene.camera.name not in bpy.data.objects:
        cam=bpy.data.cameras.new('Reference');ob=bpy.data.objects.new('Reference',cam);scene.collection.objects.link(ob);scene.camera=ob
    ob=scene.camera;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=orientation(axis,sign);normal=ob.rotation_quaternion@Vector((0,0,1));ob.location=Vector((50,50,50))+normal*250;ob.data.type='ORTHO';ob.data.ortho_scale=100;ob.data.clip_end=1000
    choose(state,axis,sign<0);scene.render.resolution_x=scene.render.resolution_y=100;scene.render.resolution_percentage=100;scene.render.film_transparent=True

def render(state,label,axis='XY',sign=1):
    camera(state,axis,sign);scene=bpy.context.scene;scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='32'
    path=OUT/'accuracy'/f'{label}.exr';path.parent.mkdir(exist_ok=True);scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(str(path),check_existing=False);pixels=np.array(im.pixels[:]).reshape(100,100,4);bpy.data.images.remove(im);return pixels

def rgba(record,p):
    scalar=np.load(record['encoded']).astype(np.float64)/65535;settings=record['manifest']['settings']
    a=transfer.remap(scalar,settings,p.low,p.high,p.log_scale)
    if p.affect_transparency:a=np.clip((a-.5)*p.contrast+.5+p.brightness,0,1)
    a*=p.opacity*(scalar>0);a*=a>=p.clip_alpha
    c=transfer.remap(scalar,settings,p.clow if p.independent_colours else p.low,p.chigh if p.independent_colours else p.high,p.colour_log if p.independent_colours else p.log_scale);c=np.clip((c-.5)*p.contrast+.5+p.brightness,0,1)
    rgb=np.repeat(c[...,None],3,axis=-1) if p.scheme=='GREY' else palettes.table(p.scheme)[np.minimum((c*256).astype(int),255),:3]
    return rgb*np.asarray(p.base_colour),a

def reference(state,axis,sign=1):
    signature=repr([vars(p) for p in state['props']])
    if state.get('reference_signature')!=signature:
        state['reference_fields']=[rgba(r,p) for r,p in zip(state['fixtures'],state['props'])];state['reference_signature']=signature
    fields=state['reference_fields'];out=np.zeros((100,100,4))
    indices=range(100) if sign>0 else reversed(range(100))
    if state['mode']=='2D':indices=[state['frame']]
    for i in indices:
        for c,a in reversed(fields):
            if axis=='XY':rgb,alpha=c[i,:,:],a[i,:,:]
            elif axis=='XZ':rgb,alpha=c[:,i,:],a[:,i,:]
            else:rgb,alpha=np.transpose(c[:,:,i],(1,0,2)),a[:,:,i].T
            out[:,:,:3]=rgb*alpha[...,None]+out[:,:,:3]*(1-alpha[...,None]);out[:,:,3]=alpha+out[:,:,3]*(1-alpha)
    flip=(axis=='XY' and sign>0) or (axis!='XY' and sign<0)
    return out[:,::-1] if flip else out

def counts(state):return dict(objects=len(state['objects']),planes=sum(len(o.data.polygons) for o in state['objects']),materials=len(bpy.data.materials),groups=len(state['groups']),scalar_images=len(state['pool']),images=len(bpy.data.images))
