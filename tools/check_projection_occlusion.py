"""Depth-reduction oracle, actual mesh depth, launcher audit and native screenshots."""
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import traceback

sys.dont_write_bytecode=True
import bpy
import gpu
import numpy as np
from mathutils import Matrix
from PIL import Image,ImageDraw

REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'FRELLED 6'),str(REPO/'tools')]
import projection_probe as probe
import check_projection_probe as base
OUT=base.OUT
check=base.check
handle=None
started=False
capture_index=0
captures=[]
cases=[(view,mode,True) for view in ('SKY','OBLIQUE') for mode in probe.MODES]
cases += [('SKY','MAXIMUM',False),('OBLIQUE','MAXIMUM',False)]


def depth_texture(array):
    values=np.asarray(array,dtype=np.float32)
    texture=gpu.types.GPUTexture((values.shape[1],values.shape[0]),format='R32F',
        data=gpu.types.Buffer('FLOAT',values.size,values.ravel()))
    texture.filter_mode(False)
    return texture


def numeric():
    width,height=13,11
    rng=np.random.default_rng(511)
    values=rng.uniform(-2,6,size=(7,5,6)).astype(np.float32)
    values[:,0,0]=np.nan; values[0,1,1]=np.inf; values[1,1,1]=-np.inf
    codes,valid,encoding=probe.encode(values); decoded=probe.decode(codes,encoding)
    r=probe.Renderer(codes,valid,encoding)
    for label,direction in [('axial',(0,0,1)),('reversed',(0,0,-1)),('oblique',(.37,.52,1))]:
        inverse=base.inverse_for(codes.shape,direction)
        for stop in (.1,.43,.57,.9):
            depth=np.full((height,width),stop,np.float32)
            base.compare(r,decoded,valid,'depth-'+label+'-'+str(stop),inverse,
                depth_texture=depth_texture(depth),stop_depth=depth)
    inverse=base.inverse_for(codes.shape,(.37,.52,1)); inverse[3][2]=.15
    depth=np.tile(np.linspace(.1,.9,width,dtype=np.float32),(height,1))
    base.compare(r,decoded,valid,'depth-perspective-sparse-cutoff',inverse,stride=2,cutoff=.2,
        depth_texture=depth_texture(depth),stop_depth=depth)

    # Independent accumulation reference on the foreground subset.
    line=np.array([.1,.2,.3,.4,.5,.6,.7],np.float32).reshape(7,1,1)
    lc,lv,le=probe.encode(line); ld=probe.decode(lc,le)
    lr=probe.Renderer(lc,lv,le)
    matrix=Matrix(((1,0,0,.5),(0,1,0,.5),(0,0,7,3.5),(0,0,0,1)))
    rgb=alpha=0.
    # A stop at z=3.92 includes four voxel centres.
    for value in ld[:4,0,0]:
        a=float(value)*.2; rgb+=(1-alpha)*a*float(value); alpha+=(1-alpha)*a
    expected=rgb*12.92 if rgb<=.0031308 else 1.055*rgb**(1/2.4)-.055
    actual=base.read(lr.offscreen(1,1,matrix,'ACCUMULATION',limits=(0,1),opacity=.2,
        depth_texture=depth_texture(np.array([[.53]],np.float32))))[0,0,0]
    check('Accumulation uses only foreground samples',abs(actual-expected)<2e-6)
    transparent=base.read(lr.offscreen(1,1,matrix,'MAXIMUM',depth_texture=depth_texture(np.array([[.1]],np.float32))))
    check('Object before cube receives no volume colour or coverage',np.all(transparent==0))
    lr.close_target()

    # Exercise the actual evaluated mesh pass, including newly added meshes
    # without any material slots, transforms, geometry edits and transparency.
    module=bpy.app.driver_namespace[probe.KEY]['module']
    opaque=module['_opaque']
    hidden={o.name:o.hide_get() for o in bpy.context.scene.objects}
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH': ob.hide_set(True)
    mesh=bpy.data.meshes.new('Check plane')
    mesh.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)])
    ob=bpy.data.objects.new('Check plane',mesh); bpy.context.scene.collection.objects.link(ob)
    inverse=base.inverse_for(codes.shape,(.37,.52,1))
    context=SimpleNamespace(view_layer=bpy.context.view_layer,space_data=bpy.context.space_data,
        region_data=SimpleNamespace(perspective_matrix=inverse.inverted()),
        evaluated_depsgraph_get=bpy.context.evaluated_depsgraph_get)
    for label,z in [('new-unmaterialled-mesh',3.73),('moved-mesh',5.13),('edited-mesh',5.83)]:
        if label=='edited-mesh':
            for v in mesh.vertices: v.co.z+=.7
            mesh.update()
        else: ob.location.z=z
        bpy.context.view_layer.update()
        texture=opaque.render(context,width,height)
        with opaque.framebuffer.bind():
            actual_depth=np.array(opaque.framebuffer.read_depth(0,0,width,height)).reshape(height,width)
        matrix=np.asarray(inverse,dtype=np.float64)
        projection=np.linalg.inv(matrix)
        expected_depth=np.ones((height,width),np.float64)
        for y in range(height):
            for x in range(width):
                ndc=np.array([(x+.5)/width*2-1,(y+.5)/height*2-1,-1,1])
                a=matrix@ndc; ndc[2]=1; b=matrix@ndc
                origin=a[:3]/a[3]; ray=b[:3]/b[3]-origin
                position=origin+ray*((z-origin[2])/ray[2])
                projected=projection@np.r_[position,1]
                d=projected[2]/projected[3]*.5+.5
                if 0<=d<=1: expected_depth[y,x]=d
        # At this deliberately tiny raster size, tilted-triangle interpolation
        # differs by a few 1e-5 in normalised depth. Allow less than 0.003
        # voxel in this fixture. The stronger check below
        # requires exactly the expected sample counts and reduced intensities.
        if not np.allclose(actual_depth,expected_depth,rtol=0,atol=1e-4):
            raise AssertionError(label+' raster depth: actual '+repr(actual_depth[[0,height//2,-1]][:,[0,width//2,-1]].tolist())+
                ' expected '+repr(expected_depth[[0,height//2,-1]][:,[0,width//2,-1]].tolist()))
        check(label+' actual raster depth',True)
        base.compare(r,decoded,valid,label,inverse,depth_texture=texture,stop_depth=expected_depth)
    material=bpy.data.materials.new('Check transparent'); material.use_nodes=True
    material.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.2
    ob.data.materials.append(material)
    opaque.render(context,width,height)
    with opaque.framebuffer.bind():
        actual_depth=np.array(opaque.framebuffer.read_depth(0,0,width,height))
    check('Transparent mesh excluded from opaque termination',np.all(actual_depth==1))
    bpy.data.objects.remove(ob,do_unlink=True); bpy.data.meshes.remove(mesh); bpy.data.materials.remove(material)
    for name,was_hidden in hidden.items(): bpy.data.objects[name].hide_set(was_hidden)
    bpy.context.view_layer.update()
    r.close_target()
    check('3D cursor enabled in saved view',bpy.context.space_data.overlay.show_cursor)
    check('Cursor starts outside cube',abs(bpy.context.scene.cursor.location.x)>150)
    check('Opaque occlusion enabled by default',bpy.context.scene.projection_settings.occlusion)


def fail():
    (OUT/'occlusion-failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
    traceback.print_exc()
    bpy.app.timers.register(quit_blender,first_interval=.5)


def run_once():
    global started
    if started: return
    started=True
    try:
        check('Actual command launcher opened intended blend',Path(bpy.data.filepath).resolve()==(OUT/'M33_Projection.blend').resolve())
        check('Actual launcher enabled trusted startup',probe.KEY in bpy.app.driver_namespace)
        numeric()
        bpy.app.timers.register(prepare_capture,first_interval=.5)
    except Exception: fail()


def prepare_capture():
    try:
        if capture_index>=len(cases): return finish()
        view,mode,occlusion=cases[capture_index]
        area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        with bpy.context.temp_override(area=area,region=region):
            bpy.ops.projection_probe.view(direction=view)
        p=bpy.context.scene.projection_settings
        p.mode=mode; p.occlusion=occlusion; p.pixels='1'
        area.tag_redraw()
        bpy.app.timers.register(capture,first_interval=1.)
    except Exception: fail()


def capture():
    global capture_index
    try:
        view,mode,occlusion=cases[capture_index]
        name=view.lower()+'-'+mode.lower()+('-depth' if occlusion else '-no-depth')
        bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
        captures.append(name)
        module=bpy.app.driver_namespace[probe.KEY]['module']
        check(name+' native draw',not module['_error'])
        capture_index+=1
        bpy.app.timers.register(prepare_capture,first_interval=.1)
    except Exception: fail()


def finish():
    try:
        for view in ('sky','oblique'):
            sheet=Image.new('RGB',(1080,620),(24,24,24))
            for i,mode in enumerate(probe.MODES):
                shot=Image.open(OUT/(view+'-'+mode.lower()+'-depth.png'))
                area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
                side=next(r for r in area.regions if r.type=='UI').width
                viewport=shot.crop((area.x,shot.height-area.y-area.height,area.x+area.width-side,shot.height-area.y))
                viewport.thumbnail((360,280))
                x,y=i%3*360,i//3*310
                sheet.paste(viewport,(x+(360-viewport.width)//2,y+25))
                ImageDraw.Draw(sheet).text((x+10,y+5),probe.LABELS[i],fill='white')
            sheet.save(OUT/(view+'-occlusion-comparison.png'))
        (OUT/'occlusion-checks.json').write_text(json.dumps(dict(passed=len(base.checks),checks=base.checks,
            comparisons=base.records,captures=captures,launch_file=bpy.data.filepath),indent=2),encoding='utf-8')
        print('OCCLUSION_CHECKS '+str(len(base.checks)),flush=True)
        bpy.types.SpaceView3D.draw_handler_remove(handle,'WINDOW')
        bpy.app.driver_namespace[probe.KEY]['module']['cleanup']()
        bpy.context.preferences.filepaths.save_version=0
        return quit_blender()
    except Exception: fail()


def quit_blender():
    bpy.ops.wm.quit_blender()


if __name__=='__main__':
    handle=bpy.types.SpaceView3D.draw_handler_add(run_once,(),'WINDOW','POST_PIXEL')
