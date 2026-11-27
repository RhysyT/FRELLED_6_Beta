"""Targeted native composition check reusing the retained a7 production fixture."""
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'tools'))
import check_stage39a as base
from check_stage39a import bpy, np, Image, Vector, geometry, lookup_transfer, modes, runtime, Renderer
from analyze_stage39a_viewport import measure,TOLERANCE

# Display RGB tolerances, before captures. These are separate from the existing
# linear-target tolerances. Repeated Eevee frames also expose unstable references.
records=[]
checks=[]
selection_only=os.environ.get('FRELLED_STAGE39_SELECTION')=='1'
selection=[]


def capture(label):
    path=base.OUT/'capture-window.png'
    bpy.ops.screen.screenshot(filepath=str(path))
    region=next(r for r in base.area.regions if r.type=='WINDOW')
    with Image.open(path) as image:
        crop=image.crop((region.x,image.height-region.y-region.height,
                         region.x+region.width,image.height-region.y))
        crop.save(base.OUT/(label+'.png'))
        return np.asarray(crop.convert('RGB'),np.float32)/255


def scenario():
    yield 1.
    runtime.setup()
    for fn in (runtime.tick,runtime.setup):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)
    scene=bpy.context.scene;window=bpy.context.window
    base.area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    base.view=base.area.spaces.active
    view=base.view;view.overlay.show_overlays=False
    view.show_gizmo=False;view.show_region_ui=view.show_region_toolbar=False
    view.region_3d.use_clip_planes=False;view.shading.type='MATERIAL'
    view.shading.use_scene_world=True
    scene.world=bpy.data.worlds.new('Stage39A viewport backgrounds');scene.world.use_nodes=True
    world=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
    scene.render.film_transparent=False
    scene.render.preview_pixel_size='1'
    scene.eevee.taa_samples=scene.eevee.taa_render_samples=1
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.view_settings.exposure=0;scene.view_settings.gamma=1
    p=scene.frelled;p.opacity=.1;p.spectral_stretch=2.3
    base.group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset']
                    and g.get('frelled_appearance_version')==6 and g.get('frelled_mode','3D')=='3D')
    runtime.frame_cube(scene,modes.manifest(scene)['shape'])
    view.region_3d.view_perspective='ORTHO'
    base.handle=bpy.types.SpaceView3D.draw_handler_add(base.draw,(),'WINDOW','POST_VIEW')
    for projection in (('XY',) if selection_only else ('XY','XZ','ZY')):
        geometry.apply_projection(scene,projection,False)
        scene.view_layers[0].update()
        ob=next(o for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset']
                and c.get('projection')==projection and c.get('frelled_mode','3D')=='3D' for o in c.objects)
        base.renderer=Renderer(*base.production_slices(ob))
        if selection_only:
            p.scheme='viridis';geometry.set_appearance(scene);base.renderer.transfer(base.table_pixels())
            view.region_3d.view_rotation=Vector((.65,-1,.4)).to_track_quat('Z','Y')
            geometry.apply_projection(scene,projection,True);base.isolate_cube(scene)
            world.inputs[0].default_value=(0,0,0,1)
            base.select_method('float');base.area.tag_redraw();yield .7
            reference=capture('suppression-transparent')
            for display in ('WIRE','BOUNDS'):
                # Keep the native lookup connected and suppress its surface using
                # the object's viewport display type, instead of hiding it.
                base.method='float';lookup_transfer.route(base.group,True)
                ob.display_type=display;scene.view_layers[0].update()
                base.area.tag_redraw();yield .7
                hidden=capture('suppression-'+display)
                difference=float(np.abs(reference-hidden).mean())
                base.check(display+' suppresses native colour without hiding object',
                           difference<.0001 and not ob.hide_get())
                for other in scene.objects:
                    if other.name in window.view_layer.objects:
                        other.select_set(False)
                ob.hide_select=False;ob.select_set(True);window.view_layer.objects.active=ob
                view.overlay.show_overlays=True;base.area.tag_redraw();yield .5
                selected=capture('selected-'+display)
                rgb=selected[100:-100,100:-100,:]
                orange=(rgb[:,:,0]>.65)&(rgb[:,:,1]>.2)&(rgb[:,:,1]<.75)&(rgb[:,:,2]<.2)
                count=int(orange.sum())
                selection.append(dict(display=display,mean_difference=difference,orange_pixels=count,
                                      selected=ob.select_get(),outline_detected=count>500))
                print(selection[-1],flush=True)
                view.overlay.show_overlays=False;ob.select_set(False)
            base.renderer.close();base.renderer=None
            base.check('BOUNDS retains selection and a visible outline',
                       any(s['display']=='BOUNDS' and s['selected'] and s['outline_detected'] for s in selection))
            continue
        for scheme in ('GREY','viridis'):
            p.scheme=scheme;geometry.set_appearance(scene);base.renderer.transfer(base.table_pixels())
            for side in (-1,1):
                direction=Vector((.65,-1,.4))*side
                view.region_3d.view_rotation=direction.to_track_quat('Z','Y')
                geometry.apply_projection(scene,projection,direction[geometry.AXES[projection]]<0)
                base.isolate_cube(scene)
                for background in (0.,.12):
                    world.inputs[0].default_value=(background,)*3+(1.,)
                    label=f'{projection}-{scheme}-{side}-{background}'
                    images=[]
                    for index,method in enumerate(('eevee','float','eevee')):
                        base.select_method(method);base.area.tag_redraw();yield .35
                        if base.draw_error:
                            raise RuntimeError(base.draw_error)
                        images.append(capture(label+'-'+str(index)+'-'+method))
                    native,custom,repeated=images
                    stable=float(np.abs(native-repeated).max())
                    result=dict(label=label,reference_repeat_maximum=stable,
                                **measure(native,custom,background))
                    records.append(result)
                    print(result,flush=True)
        base.renderer.close();base.renderer=None
    if not selection_only:
        base.check('All 24 corrected viewport comparisons meet declared tolerance',
                   all(r['within_tolerance'] for r in records))
        base.check('Repeated native references stable',all(r['reference_repeat_maximum']<=1/255 for r in records))


def finish(failure=None):
    import json
    if base.handle:
        bpy.types.SpaceView3D.draw_handler_remove(base.handle,'WINDOW');base.handle=None
    if base.renderer:
        base.renderer.close();base.renderer=None
    (base.OUT/'report.json').write_text(json.dumps(dict(passed=failure is None,error=failure,
        checks=base.checks,comparisons=records,tolerance=TOLERANCE,
        fixture='G39/a7/p/temp/quit.blend',selection=selection,
        correction='Standard/sRGB to gamma-2.2 UI-linear'),indent=2)+'\n')
    bpy.ops.wm.quit_blender()


assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
bpy.ops.wm.open_mainfile(filepath=str(REPO.parent/'Beta Release Testing/G39/a7/p/temp/quit.blend'),use_scripts=True)
sequence=scenario()


def tick():
    try:
        return next(sequence)
    except StopIteration:
        finish();return None
    except BaseException:
        failure=traceback.format_exc();traceback.print_exc();finish(failure);return None


bpy.app.timers.register(tick,first_interval=.5)
