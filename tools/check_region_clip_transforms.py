"""Transforms update clipping uniforms without changing compiled shader inputs."""
import json
from pathlib import Path
import runpy
import bpy

# Reuse the three-stack cache fixture, then exercise its live clipping resources.
fixture=runpy.run_path(str(Path(__file__).with_name('check_region_clip_projection_cache.py')))
from viewer import figure_preview as preview,figure_capture,work_paths
scene=fixture['scene'];owner=fixture['owner'];switch=fixture['switch']
scene.frelled.region_clip=True
for projection in fixture['stacks']:switch(projection)
group=preview.groups(scene)[0]
image=bpy.data.images[group['frelled_clip_parameters']]

def graph():
    result=[]
    for tree in [group,*[mat.node_tree for ob in fixture['stacks'].values() for mat in ob.data.materials]]:
        nodes=[]
        for node in tree.nodes:
            inputs=[]
            for socket in node.inputs:
                value=getattr(socket,'default_value',None)
                if value is not None and not isinstance(value,(str,bool,int,float)):
                    value=tuple(value)
                inputs.append(value)
            nodes.append((node.as_pointer(),tuple(inputs)))
        result.append((tuple(nodes),tuple((l.from_socket.as_pointer(),l.to_socket.as_pointer()) for l in tree.links)))
    return result

initial=graph();image_id=image.as_pointer();checks=[]
def check(label,value):
    assert value,label
    checks.append(label);print('PASS: '+label,flush=True)
for kind in ('translation','scale','rotation'):
    previous=tuple(image.pixels[:])
    for i in range(8):
        if kind=='translation':owner.location.x+=.125
        elif kind=='scale':owner.scale.y+=.025
        else:owner.rotation_euler.z+=.025
        switch('XY')
    check(kind+' changes plane uniforms without altering shader nodes, links or constants',tuple(image.pixels[:])!=previous and graph()==initial)
check('All transforms reuse the same small float texture',image.as_pointer()==image_id and tuple(image.size)==(4,1) and image.is_float)
owner.data.vertices[0].co.x-=.2
switch('XZ')
check('Mesh edits also keep the shader graph unchanged',graph()==initial)
scene.frelled.region_clip=False
switch('XY')
check('Disabling clipping removes the parameter image and all projection masks',not preview.groups(scene) and image_id not in {im.as_pointer() for im in bpy.data.images})
out=work_paths.directory('Region clip transform checks')
(out/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
