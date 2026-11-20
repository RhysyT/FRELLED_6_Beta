"""Switch identical M33 slice materials between minimal and production graphs."""
import bpy
from pathlib import Path

_shader_entry = __name__
__name__ = 'shader_probe_helpers'
_m33_text = bpy.data.texts.get('m33_texture_probe.py')
exec(compile(_m33_text.as_string() if _m33_text else
             Path(__file__).with_name('m33_texture_probe.py').read_text(encoding='utf-8'),
             'm33_texture_probe.py','exec'),globals())
__name__ = _shader_entry

VERSION='3.0-shader'
KEY='_frelled_m33_shader_probe'
_m33_snapshot=snapshot
_selected_shader=None
_last_opacity=None


def apply(self=None, context=None):
    global _error,_selected_shader,_last_opacity
    _error=''
    for window,area in views():
        scene=window.scene
        p=scene.transparency_probe
        scene.eevee.taa_samples=int(p.samples)
        scene.render.preview_pixel_size=p.pixels
        for ob in scene.objects:
            if ob.get('probe_mode'):
                visible=not p.paused and p.mode in ('A','F') and ob['probe_count']==int(p.count)
                ob.hide_set(not visible,view_layer=window.view_layer)
                ob.hide_render=not visible
        shader='F' if p.mode=='F' else 'A'
        if shader!=_selected_shader:
            for mat in bpy.data.materials:
                if mat.get('m33_slice'):
                    nodes,links=mat.node_tree.nodes,mat.node_tree.links
                    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
                    source=nodes['Production appearance'] if shader=='F' else next(n for n in nodes if n.type=='MIX_SHADER')
                    links.new(source.outputs[0],output.inputs['Surface'])
            _selected_shader=shader
        if _last_opacity!=p.opacity:
            for mat in bpy.data.materials:
                if mat.get('m33_slice'):
                    mat.node_tree.nodes['Opacity'].inputs[1].default_value=p.opacity
            group=bpy.data.node_groups['FRELLED production appearance']
            image=group.nodes['Display parameters 0'].image
            data=list(image.pixels[:]);data[4]=p.opacity
            image.pixels.foreach_set(data);image.update()
            _last_opacity=p.opacity
        area.spaces.active.shading.type='SOLID' if p.mode=='C' or p.paused else 'MATERIAL'
        area.tag_redraw()


def draw():
    context=bpy.context
    if context.scene and context.scene.get(MARKER)==VERSION and context.region_data:
        p=context.scene.transparency_probe
        if p.mode in ('A','F') and not p.paused:
            direction=context.region_data.view_rotation @ Vector((0,0,1))
            reverse=direction[NORMAL[p.count]]<0
            ob=bpy.data.objects['A_'+p.count]
            if _last_side.get(p.count)!=reverse:
                mats=sorted(list(ob.data.materials),key=lambda m:m['slice_index'],reverse=reverse)
                ob.data.materials.clear()
                for mat in mats:ob.data.materials.append(mat)
                for poly in ob.data.polygons:
                    poly.material_index=int(p.count)-1-poly.index if reverse else poly.index
                ob.data.update();_last_side[p.count]=reverse;context.area.tag_redraw()
    _original_draw()  # Uniform helper owns exception handling and short-sample readback.


def snapshot(context):
    result=_m33_snapshot(context)
    result['shader_variant']={'A':'minimal Eevee','F':'production FRELLED graph','C':'minimal direct GPU'}[context.scene.transparency_probe.mode]
    result['shader_source_hashes']=json.loads(context.scene['shader_source_hashes'])
    return result


class ShaderProbeSettings(bpy.types.PropertyGroup):
    __annotations__=dict(M33Settings.__annotations__)
    mode:bpy.props.EnumProperty(name='Drawing method',items=[
        ('A','A: Eevee, minimal shader','Simple scalar greyscale and opacity'),
        ('F','F: Eevee, FRELLED shader','The production appearance graph with matched greyscale and opacity settings'),
        ('C','C: Direct GPU, minimal shader','Previous direct GPU texture path for reference')],default='A',update=apply)
    # Rebind all callbacks so inherited properties cannot call the old controller.
    count:bpy.props.EnumProperty(name='Projection',items=[('80','XY (80)','80 planes'),('270','XZ (270)','270 planes'),('300','ZY (300)','300 planes')],default='80',update=apply)
    pixels:bpy.props.EnumProperty(name='Viewport pixel size',items=[(x,x,x+' screen pixels per side') for x in ('1','2','4')],default='1',update=apply)
    samples:bpy.props.EnumProperty(name='Eevee samples',items=[('1','1','One sample'),('16','16','Sixteen samples'),('0','Unlimited','Unlimited refinement, FRELLED default')],default='1',update=apply)
    opacity:bpy.props.FloatProperty(name='Maximum opacity',default=.1,min=0,max=1,update=apply)
    paused:bpy.props.BoolProperty(name='Pause drawing',default=False,update=apply)


class ShaderProbePanel(bpy.types.Panel):
    bl_label='M33 shader comparison'
    bl_idname='PROBE_PT_m33_shader'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Probe'
    @classmethod
    def poll(cls,context):
        return context.scene.get(MARKER)==VERSION and hasattr(context.scene,'transparency_probe')
    def draw(self,context):
        layout=self.layout;p=context.scene.transparency_probe
        c=layout.column();c.enabled=_trial is None
        c.prop(p,'mode',text='')
        c.label(text='Projection (all slices)');c.row().prop(p,'count',expand=True)
        c.prop(p,'opacity')
        c.label(text='Viewport pixel size');c.row().prop(p,'pixels',expand=True)
        s=c.column();s.enabled=p.mode!='C';s.label(text='Eevee samples');s.prop(p,'samples',text='')
        c.operator('transparency_probe.reset_view')
        layout.operator('transparency_probe.pause',text='Resume drawing' if p.paused else 'Pause drawing')
        layout.label(text='Compare A and F at the same settings.')
        row=layout.row();row.enabled=_trial is None and not p.paused and not _error
        row.operator('transparency_probe.sample')
        if _trial:layout.label(text=f"Recording {len(_trial['times'])}/8 samples...")
        elif _results and _results[-1]['median_ms'] is not None:
            layout.label(text=f"Last: {_results[-1]['median_ms']:.1f} ms (not FPS)")
        if _error:layout.label(text='GPU error. Please save a report.',icon='ERROR')
        layout.label(text='Notes for the next sample');layout.prop(p,'notes',text='')
        row=layout.row();row.enabled=_trial is None;row.operator('transparency_probe.save_report')
        layout.label(text=f'Samples in memory: {len(_results)}')


ProbeSettings=ShaderProbeSettings
CLASSES=(ShaderProbeSettings,PROBE_OT_reset,PROBE_OT_pause,PROBE_OT_sample,PROBE_OT_save,ShaderProbePanel)

if __name__=='__main__':start()
