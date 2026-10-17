"""Self-contained startup for the reusable-master cube experiments."""
import bpy
import time
from array import array
from mathutils import Vector
KEY='_master_cube_switcher'
AXES={'XY':2,'XZ':1,'ZY':0}

def reverse_slots(mesh,reverse):
    if bool(mesh.get('reverse_order',False))==reverse:
        return
    mats=list(mesh.materials)
    indices=array('i',[0])*len(mesh.polygons)
    mesh.polygons.foreach_get('material_index',indices)
    mesh.materials.clear()
    for mat in reversed(mats):
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',array('i',(len(mats)-1-i for i in indices)))
    mesh['reverse_order']=reverse
    mesh.update()

def choose(direction,current=None):
    scores={p:abs(direction[a]) for p,a in AXES.items()}
    best=max(scores,key=scores.get)
    return current if current in scores and scores[best]<scores[current]*1.06 else best

def apply(scene,projection,negative):
    static=scene.get('switch_mode')=='six_static'
    target='Cube_'+projection+('_Neg' if static and negative else '_Pos')
    for coll in scene.collection.children:
        if coll.name.startswith('Cube_'):
            hidden=coll.name!=target
            if coll.hide_viewport!=hidden:
                coll.hide_viewport=hidden
            if coll.hide_render!=hidden:
                coll.hide_render=hidden
    if not static:
        for ob in bpy.data.collections[target].objects:
            reverse_slots(ob.data,negative)
    scene['current_projection']=projection

class CUBE_OT_start(bpy.types.Operator):
    bl_idname='view3d.master_cube_start'
    bl_label='Cube Start Switching'
    def execute(self,context):
        old=bpy.app.driver_namespace.get(KEY)
        if old:
            old['active']=False
        self.state={'active':True}
        bpy.app.driver_namespace[KEY]=self.state
        self.window=context.window
        self.scene=context.scene
        self.last=0.0
        self.timer=context.window_manager.event_timer_add(.15,window=self.window)
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}
    def modal(self,context,event):
        if not self.state['active'] or context.scene!=self.scene:
            context.window_manager.event_timer_remove(self.timer)
            return {'CANCELLED'}
        now=time.monotonic()
        if event.type=='TIMER' and now-self.last>=.14:
            self.last=now
            areas=[a for a in self.window.screen.areas if a.type=='VIEW_3D']
            if areas:
                region=max(areas,key=lambda a:a.width*a.height).spaces.active.region_3d
                direction=region.view_rotation @ Vector((0,0,1))
                p=choose(direction,self.scene.get('current_projection'))
                apply(self.scene,p,direction[AXES[p]]<0)
        return {'PASS_THROUGH'}

class CUBE_OT_stop(bpy.types.Operator):
    bl_idname='view3d.master_cube_stop'
    bl_label='Cube Stop Switching'
    def execute(self,context):
        state=bpy.app.driver_namespace.get(KEY)
        if state:
            state['active']=False
        return {'FINISHED'}

def menu(self,context):
    if context.scene and context.scene.get('master_cube_test'):
        self.layout.separator()
        self.layout.operator('view3d.master_cube_start')
        self.layout.operator('view3d.master_cube_stop')

def start():
    for window in bpy.context.window_manager.windows:
        if window.scene.get('master_cube_test'):
            with bpy.context.temp_override(window=window):
                bpy.ops.view3d.master_cube_start()
            return None
    return None

def register():
    old=getattr(bpy.types.VIEW3D_MT_view,'_master_cube_menu',None)
    if old:
        bpy.types.VIEW3D_MT_view.remove(old)
    for cls in (CUBE_OT_start,CUBE_OT_stop):
        old=bpy.types.Operator.bl_rna_get_subclass_py('VIEW3D_OT_'+cls.bl_idname.split('.')[1])
        if old:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(cls)
    bpy.types.VIEW3D_MT_view.append(menu)
    bpy.types.VIEW3D_MT_view._master_cube_menu=menu
    if not bpy.app.background:
        bpy.app.timers.register(start,first_interval=.5)
register()
