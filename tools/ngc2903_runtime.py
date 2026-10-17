"""NGC2903 prototype startup, embedded and auto-executed by the new launchers."""
import bpy
import time
from array import array
from mathutils import Vector
KEY='_ngc2903_switcher'
NAMES=('NGC2903_XY','NGC2903_XZ','NGC2903_ZY')
AXES=dict(zip(NAMES,(2,1,0)))

def choose_projection(direction,current=None):
    scores={n:abs(direction[a]) for n,a in AXES.items()}
    best=max(scores,key=scores.get)
    return current if current in scores and scores[best]<scores[current]*1.06 else best

def set_material_order(mesh,reverse):
    if bool(mesh.get('ngc2903_reversed',False))==reverse:
        return
    materials=list(mesh.materials)
    indices=array('i',[0])*len(mesh.polygons)
    mesh.polygons.foreach_get('material_index',indices)
    mesh.materials.clear()
    for mat in reversed(materials):
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',array('i',(len(materials)-1-i for i in indices)))
    mesh['ngc2903_reversed']=reverse
    mesh.update()

def apply_projection(scene,name,direction=None):
    for candidate in NAMES:
        coll=bpy.data.collections.get(candidate)
        if coll:
            hidden=candidate!=name
            if coll.hide_viewport!=hidden:
                coll.hide_viewport=hidden
            if coll.hide_render!=hidden:
                coll.hide_render=hidden
    if direction is not None and scene.get('ngc2903_reverse_material_order',False):
        for ob in bpy.data.collections[name].objects:
            set_material_order(ob.data,direction[AXES[name]]<0)
    if scene.get('ngc2903_projection')!=name:
        scene['ngc2903_projection']=name

class NGC2903_OT_start(bpy.types.Operator):
    bl_idname='view3d.ngc2903_start_switching'
    bl_label='NGC2903 Start Switching'
    _timer=None
    def execute(self,context):
        previous=bpy.app.driver_namespace.get(KEY)
        if previous:
            previous['active']=False
        self._state={'active':True}
        bpy.app.driver_namespace[KEY]=self._state
        self._window=context.window
        self._scene=context.scene
        self._last_update=0.0
        self._timer=context.window_manager.event_timer_add(.15,window=self._window)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}
    def modal(self,context,event):
        if not self._state['active'] or context.scene!=self._scene:
            self.cancel(context)
            return {'CANCELLED'}
        now=time.monotonic()
        if event.type=='TIMER' and now-self._last_update>=.14:
            self._last_update=now
            areas=[a for a in self._window.screen.areas if a.type=='VIEW_3D']
            if areas:
                region=max(areas,key=lambda a:a.width*a.height).spaces.active.region_3d
                if region:
                    direction=region.view_rotation @ Vector((0,0,1))
                    apply_projection(self._scene,choose_projection(direction,self._scene.get('ngc2903_projection')),direction)
        return {'PASS_THROUGH'}
    def cancel(self,context):
        self._state['active']=False
        if self._timer:
            context.window_manager.event_timer_remove(self._timer)
            self._timer=None

class NGC2903_OT_stop(bpy.types.Operator):
    bl_idname='view3d.ngc2903_stop_switching'
    bl_label='NGC2903 Stop Switching'
    def execute(self,context):
        state=bpy.app.driver_namespace.get(KEY)
        if state:
            state['active']=False
        return {'FINISHED'}

def draw_menu(self,context):
    if context.scene and context.scene.get('ngc2903_test'):
        self.layout.separator()
        self.layout.operator('view3d.ngc2903_start_switching')
        self.layout.operator('view3d.ngc2903_stop_switching')

def start():
    if bpy.app.background:
        return None
    for window in bpy.context.window_manager.windows:
        if window.scene.get('ngc2903_test'):
            with bpy.context.temp_override(window=window):
                bpy.ops.view3d.ngc2903_start_switching()
            print('NGC2903_AUTO_START_OK',flush=True)
            return None
    return .2

def register():
    old_menu=getattr(bpy.types.VIEW3D_MT_view,'_ngc2903_menu',None)
    if old_menu:
        bpy.types.VIEW3D_MT_view.remove(old_menu)
    for cls in (NGC2903_OT_start,NGC2903_OT_stop):
        old=bpy.types.Operator.bl_rna_get_subclass_py('VIEW3D_OT_'+cls.bl_idname.split('.')[1])
        if old:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(cls)
    bpy.types.VIEW3D_MT_view.append(draw_menu)
    bpy.types.VIEW3D_MT_view._ngc2903_menu=draw_menu
    if not bpy.app.background:
        bpy.app.timers.register(start,first_interval=.5)

# Blender imports startup text blocks; do not restrict this to __main__.
register()
