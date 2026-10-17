"""In-memory diagnostic: identical 80 M33 slices with/without unused masters. No saves."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import json
import time
from master_cube_common import OUT,material_template
results=[]
for retain in (True,False,False,True):
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'Base_8000_three.blend'),use_scripts=False)
    if not retain:
        holding=bpy.data.scenes['Master Holding']
        for ob in list(holding.objects):
            mesh=ob.data
            bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.meshes.remove(mesh)
        bpy.data.batch_remove(ids=tuple(bpy.data.materials))
    template=material_template()
    materials=[template.copy() for _ in range(80)]
    bpy.data.materials.remove(template)
    scene=bpy.data.scenes['Viewer']
    mesh=bpy.data.meshes.new('Diagnostic material users')
    for mat in materials: mesh.materials.append(mat)
    ob=bpy.data.objects.new('Diagnostic material users',mesh)
    scene.collection.objects.link(ob)
    steps={k:0.0 for k in ('open_configure','decode','pack','free','bind')}
    start=time.perf_counter()
    for i,mat in enumerate(materials):
        t=time.perf_counter()
        image=bpy.data.images.load(str(OUT/'images/M33'/f'XY_{i:05d}.png'),check_existing=False)
        image.colorspace_settings.name='Non-Color'
        image.alpha_mode='NONE'
        image.use_half_precision=False
        steps['open_configure']+=time.perf_counter()-t
        t=time.perf_counter(); _=image.pixels[0]
        steps['decode']+=time.perf_counter()-t
        t=time.perf_counter(); image.pack(); image.filepath=f'//XY_{i:05d}.png'
        steps['pack']+=time.perf_counter()-t
        t=time.perf_counter(); image.buffers_free()
        steps['free']+=time.perf_counter()-t
        t=time.perf_counter(); mat.node_tree.nodes['Slice Image'].image=image
        steps['bind']+=time.perf_counter()-t
    results.append(dict(retain_blank_masters=retain,total_materials=len(bpy.data.materials),
                        images=80,total_seconds=time.perf_counter()-start,steps_seconds=steps))
    print('MATERIAL_OVERHEAD_PROBE',json.dumps(results[-1]),flush=True)
(OUT/'material-overhead-probe.json').write_text(json.dumps(dict(
    protocol='Identical 80 real M33 XY slices; fresh base reopened each time; retention order yes/no/no/yes; remove only blank master objects, meshes and materials for control; target materials prepared before timing; no file saves or full-cube alternative imports.',
    results=results),indent=2))
