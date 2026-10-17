"""Isolated visual evidence for the first Stage 10b refinements."""
from pathlib import Path
import math, os, sys
import bpy
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/stage10b'
sys.path.insert(0, str(ROOT))
expected = (OUT/'config').resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == expected
bpy.context.preferences.use_preferences_save = False
if '--preferences' in sys.argv:
    bpy.context.preferences.view.show_splash = False
    bpy.ops.wm.save_userpref()
elif bpy.app.background:
    import viewer
    from viewer import axes
    viewer.register()
    s = bpy.context.scene
    for ob in s.objects:
        if ob.name not in axes.collection(s).objects: ob.hide_render = True
    camera = bpy.data.objects.new('Stage10b camera', bpy.data.cameras.new('Stage10b camera'))
    s.collection.objects.link(camera); s.camera = camera
    camera.data.type = 'ORTHO'
    camera.rotation_euler = (math.pi/2, 0, 0)
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x = 1100; s.render.resolution_y = 900
    s.render.resolution_percentage = 100
    s.world.color = (0,0,0)
    for size, name in ((.7,'axes-horizontal'), (3.,'axes-vertical')):
        s.frelled.spectral_stretch = 0.
        s.frelled_analysis.label_size = size
        import json
        s['frelled_axes_layout'] = json.dumps(['XY', True, 'XY', True])
        axes.update(s, force=True)
        bpy.context.view_layer.update()
        points = [o.matrix_world @ Vector(v) for o in axes.collection(s).objects
                  if o.type == 'FONT' and not o.hide_render for v in o.bound_box]
        lo = Vector((min(p.x for p in points), 0, min(p.z for p in points)))
        hi = Vector((max(p.x for p in points), 0, max(p.z for p in points)))
        centre = (hi+lo)/2
        camera.location = (centre.x, -150, centre.z)
        camera.data.ortho_scale = max(hi.x-lo.x, (hi.z-lo.z)*1100/900)*1.12
        bpy.context.view_layer.update()
        s.render.filepath = str(OUT/(name+'.png'))
        bpy.ops.render.render(write_still=True)
    viewer.unregister()
else:
    import viewer
    from viewer import jobs, operations, axes, regions
    viewer.register()
    s = bpy.context.scene
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    area.spaces.active.show_region_ui = True
    area.spaces.active.shading.type = 'MATERIAL'
    area.spaces.active.region_3d.view_location = (10,4,10)
    area.spaces.active.region_3d.view_distance = 40
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.view3d.view_axis(type='FRONT')
        from viewer import analysis
        analysis.redraw(s)
    state = {'step': 0}
    def tick():
        step = state['step']; state['step'] += 1
        if step == 0:
            # UI tab selection uses the same built-in workspace category mechanism.
            for r in area.regions:
                if r.type == 'UI': r.active_panel_category = 'FITS Analysis'
            area.tag_redraw()
        elif step == 1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'analysis-idle.png'))
            operations._synchronous = True; operations.message = 'Checking panel controls…'
            area.tag_redraw()
        elif step == 2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'analysis-busy.png'))
            operations._synchronous = False; operations.message = ''
            # Exercise the real blocking map operator and its pre-operation redraw.
            s.frelled_mapping.product = 'FLUX'
            owner = regions.regions(s)[0]
            owner.select_set(True); bpy.context.view_layer.objects.active = owner
            from viewer import maps
            original = maps.action
            def capture(*args, **kwargs):
                assert operations.busy()
                bpy.ops.screen.screenshot(filepath=str(OUT/'map-operation-busy.png'))
                return original(*args, **kwargs)
            maps.action = capture
            try:
                assert bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'}
            finally: maps.action = original
            assert not operations.busy()
        else:
            viewer.unregister(); bpy.ops.wm.quit_blender(); return None
        return 1.5
    bpy.app.timers.register(tick, first_interval=2.)
