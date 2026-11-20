"""Render all PNG16 values through actual F/L graphs, without volume blending."""
import json
import os
from pathlib import Path
import time

import bpy
import numpy as np
import OpenImageIO as oiio

OUT=Path(bpy.data.filepath).parent/'domain';OUT.mkdir(exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
ns={'__name__':'lookup_domain_helpers'}
exec(compile(bpy.data.texts['m33_lookup_probe.py'].as_string(),'m33_lookup_probe.py','exec'),ns)
configs=[(key,ns['_table_namespace']['configuration'](key)) for key in ns['_table_namespace']['PRESETS']]
configs.extend([
    ('opacity_zero',ns['_table_namespace']['configuration'](opacity=0)),
    ('opacity_one',ns['_table_namespace']['configuration'](opacity=1)),
    ('negative_brightness_no_alpha',ns['_table_namespace']['configuration'](brightness=-.2,contrast=2.3,affect=False)),
    ('zero_contrast',ns['_table_namespace']['configuration'](contrast=0,brightness=-.1)),
    ('collapsed_ranges',ns['_table_namespace']['configuration'](alpha_range=(.2,.2),colour_range=(.1,.1))),
    ('small_log_span',ns['_table_namespace']['configuration'](alpha_range=(.1,.10001),colour_range=(.2,.20002))),
    ('linear_encoding',ns['_table_namespace']['configuration'](encoding=dict(low=.001,high=1.,log=False))),
])

for group_name in ('FRELLED production appearance','FRELLED lookup appearance'):
    group=bpy.data.node_groups[group_name]
    group.interface.new_socket(name='Probe RGB',in_out='OUTPUT',socket_type='NodeSocketColor')
    group.interface.new_socket(name='Probe Alpha',in_out='OUTPUT',socket_type='NodeSocketFloat')
    nodes,links=group.nodes,group.links
    output=next(n for n in nodes if n.type=='GROUP_OUTPUT')
    if 'production' in group_name:
        emission=next(n for n in nodes if n.type=='EMISSION')
        mix=next(n for n in nodes if n.type=='MIX_SHADER')
        rgb=emission.inputs['Color'].links[0].from_socket
        alpha=mix.inputs[0].links[0].from_socket
    else:
        rgb=nodes['Transfer lookup'].outputs['Color']
        alpha=nodes['Transfer lookup'].outputs['Alpha']
    links.new(rgb,output.inputs['Probe RGB']);links.new(alpha,output.inputs['Probe Alpha'])

ramp=bpy.data.images.new('All PNG16 scalar values',width=256,height=256,alpha=True,float_buffer=True)
ramp.colorspace_settings.name='Non-Color';ramp.alpha_mode='CHANNEL_PACKED';ramp.use_half_precision=False
rgba=np.ones((256,256,4),dtype=np.float32)
rgba[:,:,:3]=(np.arange(65536,dtype=np.float32)/65535).reshape(256,256,1)
ramp.pixels.foreach_set(rgba.ravel());ramp.update()
scene=bpy.data.scenes.new('Numerical transfer audit')
scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=1;scene.eevee.use_shadows=False
scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_depth='32'
scene.render.image_settings.color_mode='RGBA';scene.render.dither_intensity=0
scene.view_settings.view_transform='Standard';scene.render.film_transparent=False
world=bpy.data.worlds.new('Audit black');world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Strength'].default_value=0;scene.world=world
camera_data=bpy.data.cameras.new('Audit camera');camera_data.type='ORTHO';camera_data.ortho_scale=512
camera=bpy.data.objects.new('Audit camera',camera_data);camera.location=(256,256,10)
scene.collection.objects.link(camera);scene.camera=camera
for index,(group_name,output_name) in enumerate([
    ('FRELLED production appearance','Probe RGB'),('FRELLED production appearance','Probe Alpha'),
    ('FRELLED lookup appearance','Probe RGB'),('FRELLED lookup appearance','Probe Alpha')]):
    x=(index%2)*256;y=(index//2)*256
    mesh=bpy.data.meshes.new('Audit quad');mesh.from_pydata([(x,y,0),(x+256,y,0),(x+256,y+256,0),(x,y+256,0)],[],[(0,1,2,3)])
    uv=mesh.uv_layers.new();uv.data.foreach_set('uv',[0,0,1,0,1,1,0,1])
    ob=bpy.data.objects.new('Audit quad '+str(index),mesh);scene.collection.objects.link(ob)
    mat=bpy.data.materials.new('Audit transfer '+str(index));mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links;nodes.clear()
    tex=nodes.new('ShaderNodeTexImage');tex.image=ramp;tex.interpolation='Closest';tex.extension='CLIP'
    group=nodes.new('ShaderNodeGroup');group.node_tree=bpy.data.node_groups[group_name]
    links.new(tex.outputs['Color'],group.inputs['Scalar'])
    emission=nodes.new('ShaderNodeEmission');links.new(group.outputs[output_name],emission.inputs['Color'])
    output=nodes.new('ShaderNodeOutputMaterial');links.new(emission.outputs[0],output.inputs['Surface'])
    mesh.materials.append(mat)

records=[]
for name,config in configs:
    table=ns['refresh'](config)
    path=OUT/(name+'.exr');scene.render.filepath=str(path)
    started=time.perf_counter();bpy.ops.render.render(write_still=True,scene=scene.name)
    reader=oiio.ImageInput.open(str(path));pixels=reader.read_image(format=oiio.FLOAT);reader.close()
    pixels=np.flipud(pixels)
    f_rgb=pixels[:256,:256,:3];f_alpha=pixels[:256,256:,0]
    l_rgb=pixels[256:,:256,:3];l_alpha=pixels[256:,256:,0]
    rgb=np.abs(f_rgb-l_rgb);alpha=np.abs(f_alpha-l_alpha)
    address=np.max(np.abs(l_rgb-table[:,:,:3]))
    alpha_address=np.max(np.abs(l_alpha-table[:,:,3]))
    record=dict(case=name,config=config,scalar_values=65536,
                maximum_rgb_error=float(rgb.max()),maximum_alpha_error=float(alpha.max()),
                mean_rgb_error=float(rgb.mean()),mean_alpha_error=float(alpha.mean()),
                rgb_values_over_2e_4=int(np.count_nonzero(rgb.max(axis=2)>2e-4)),
                maximum_address_rgb_error=float(address),maximum_address_alpha_error=float(alpha_address),
                zero_alpha_mask_differences=int(np.count_nonzero((f_alpha>0)!=(l_alpha>0))),
                elapsed_seconds=time.perf_counter()-started,update=ns['_updates'][-1])
    record['passed']=bool(np.isfinite(pixels).all() and rgb.max()<=.0005 and alpha.max()<=.0005
                          and (not config['clip'] or record['zero_alpha_mask_differences']==0))
    records.append(record)
    (OUT/'domain.json').write_text(json.dumps(dict(records=records,complete=False),indent=2)+'\n')
    print('LOOKUP_DOMAIN_CASE',name,record['maximum_rgb_error'],record['maximum_alpha_error'],record['rgb_values_over_2e_4'],flush=True)

address_records=[]
index=np.arange(65536,dtype=np.uint32).reshape(256,256)
sentinel=np.ones((256,256,4),dtype=np.float32)
sentinel[:,:,0]=(index%256)/255
sentinel[:,:,1]=(index//256)/255
sentinel[:,:,2]=0
for bits in (16,8):
    ns['refresh'](ns['_table_namespace']['configuration']())
    image=bpy.data.images['FRELLED lookup table'];image.pixels.foreach_set(sentinel.ravel());image.update()
    expected=index if bits==16 else (index%256)*257
    rgba[:,:,:3]=(expected/65535).astype(np.float32)[:,:,None]
    ramp.pixels.foreach_set(rgba.ravel());ramp.update()
    path=OUT/f'address-{bits}.exr';scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True,scene=scene.name)
    reader=oiio.ImageInput.open(str(path));pixels=np.flipud(reader.read_image(format=oiio.FLOAT));reader.close()
    observed=pixels[256:,:256,:3]
    decoded=np.rint(observed[:,:,0]*255).astype(np.uint32)+256*np.rint(observed[:,:,1]*255).astype(np.uint32)
    mismatch=int(np.count_nonzero(decoded!=expected))
    address_records.append(dict(bits=bits,samples=65536,unique_values=65536 if bits==16 else 256,
                                mismatches=mismatch,passed=mismatch==0))
passed=all(r['passed'] for r in records+address_records)
(OUT/'domain.json').write_text(json.dumps(dict(records=records,address_checks=address_records,complete=True,passed=passed),indent=2)+'\n')
print('LOOKUP_DOMAIN_COMPLETE',len(records),'passed',passed,flush=True)
assert passed,'Transfer or addressing comparison failed. See domain.json'
