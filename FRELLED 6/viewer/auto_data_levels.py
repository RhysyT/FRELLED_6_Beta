"""Set live data levels from the current finite projected intensities."""
import bpy
import numpy as np
from . import projection_gpu
from .renderer_transition import Transition


def source(scene):
    from . import volumes,modes,components
    if components.enabled(scene):
        raise ValueError('Auto data levels needs an individual FITS volume')
    if modes.current(scene)=='2D' and scene.frelled.height_enabled:
        raise ValueError('Auto data levels needs a flat 2D slice')
    item=volumes.active(scene)
    if item is None or not item['visible'] or item.get('images_missing'):
        raise ValueError('Select a visible FITS volume with available images')
    projection=scene.get('frelled_projection','XY')
    collection=next((c for c in scene.collection.children if c.get('frelled_owner')==scene.get('frelled_dataset')
        and c.get('projection')==projection and c.get('frelled_mode','3D')==modes.current(scene)),None)
    if not collection or not collection.objects:
        raise ValueError('The selected FITS view is not ready')
    return collection.objects[0],item,projection


def mode(scene):
    from . import modes
    value=scene.frelled.intensity_shading
    return value if scene.frelled_encoding.renderer=='GPU' and modes.current(scene)=='3D' and value!='ACCUMULATION' else 'MAXIMUM'


def projected(context,width=256):
    from . import projection_data,scalar_encoding,opaque_gpu,gpu_clipping
    scene=context.scene
    ob,item,projection=source(scene)
    renderer=projection_gpu.Renderer(*projection_data.slices(ob,item,projection),item['manifest']['settings'],
        scalar_encoding.format_for(item['manifest']))
    try:
        height=max(1,round(width*context.region.height/context.region.width))
        texture=renderer.offscreen(width,height,context.region_data.perspective_matrix @ ob.matrix_world,
            mode=mode(scene),format='RGBA32F',diagnostic=1,depth_pass=opaque_gpu.prepare(context),
            clip_planes=gpu_clipping.cube(context),world=ob.matrix_world)
        result=np.array(texture.read(),dtype=np.float32).reshape(height,width,4)
        return result[(result[:,:,1]>0)&np.isfinite(result[:,:,0]),0]
    finally: renderer.close()


class FRELLED_OT_intensity_shading(Transition,bpy.types.Operator):
    bl_idname='frelled.intensity_shading'
    bl_label='Intensity shading'
    bl_description=projection_gpu.HEADER
    bl_options={'UNDO','BLOCKING'}
    mode:bpy.props.EnumProperty(items=projection_gpu.ITEMS)
    disable_velocity:bpy.props.BoolProperty(options={'HIDDEN','SKIP_SAVE'})
    @classmethod
    def description(cls,context,properties):
        mode=properties.mode if properties.is_property_set('mode') else context.scene.frelled.intensity_shading
        return next(item[2] for item in projection_gpu.ITEMS if item[0]==mode)
    def execute(self,context):
        if (context.scene.frelled.velocity_enabled and self.mode != context.scene.frelled.intensity_shading
                and not self.disable_velocity):
            if bpy.app.background:
                return {'CANCELLED'}
            return self.invoke(context, None)
        return self.start_transition(context, method=self.mode)

    def invoke(self,context,event):
        self.disable_velocity = False
        if context.scene.frelled.velocity_enabled and self.mode != context.scene.frelled.intensity_shading:
            self.disable_velocity = True
            return context.window_manager.invoke_props_dialog(self, width=480,
                title='Disable velocity shading?', confirm_text='Disable velocity shading')
        return self.execute(context)

    def draw(self,context):
        self.layout.label(text='Velocity shading uses "Standard accumulation".')
        self.layout.label(text='Disable velocity shading and change "Intensity shading"?')
        from .encoding_controls import renderer_dialog_buttons
        renderer_dialog_buttons(self, 'Disable velocity shading')


class FRELLED_OT_auto_data_levels(bpy.types.Operator):
    bl_idname='frelled.auto_data_levels'
    bl_label='Auto data levels'
    bl_description='Set data levels from the central 98% of valid values in this projected view.'
    bl_options={'UNDO'}
    @classmethod
    def poll(cls,context):
        from . import jobs,modes
        if context.scene and hasattr(context.scene,'frelled') and modes.current(context.scene)=='2D' and context.scene.frelled.height_enabled:
            cls.poll_message_set('Auto data levels needs a flat 2D slice')
            return False
        return (context.area is not None and context.area.type=='VIEW_3D' and context.scene
            and bool(context.scene.get('frelled_dataset')) and not jobs.active and not modes.active_build
            and not bpy.app.is_job_running('RENDER'))
    def execute(self,context):
        try:
            from . import geometry,modes,volumes,direct_gpu
            region=next(r for r in context.area.regions if r.type=='WINDOW')
            with context.temp_override(region=region):
                values=projected(bpy.context)
            if not len(values): raise ValueError('This view has no valid projected values')
            low,high=map(float,np.percentile(values,(1,99)))
            if not low<high: raise ValueError('This view has no finite intensity range to fit')
            p=context.scene.frelled
            for prefix in ('live','colour'):
                p[prefix+'_low']=low;p[prefix+'_high']=high
            context.scene.pop('frelled_min_drag_floors',None)
            geometry.set_appearance(context.scene)
            volumes.stash(context.scene)
            direct_gpu.redraw()
            return {'FINISHED'}
        except Exception as exc:
            self.report({'WARNING'},str(exc))
            return {'CANCELLED'}


CLASSES=(FRELLED_OT_intensity_shading,FRELLED_OT_auto_data_levels)
