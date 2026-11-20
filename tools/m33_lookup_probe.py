"""Controlled FRELLED-graph versus lookup-table display, without viewer changes."""
import bpy
from pathlib import Path

_lookup_entry=__name__
__name__='lookup_probe_helpers'
_shader_text=bpy.data.texts.get('m33_shader_probe.py')
exec(compile(_shader_text.as_string() if _shader_text else
             Path(__file__).with_name('m33_shader_probe.py').read_text(encoding='utf-8'),
             'm33_shader_probe.py','exec'),globals())
__name__=_lookup_entry

VERSION='4.0-lookup'
KEY='_frelled_m33_lookup_probe'
_lookup_snapshot=snapshot
_lookup_draw=draw
_reference_modules=[]
_settings_signature=None
_updates=[]
_table_source=bpy.data.texts.get('probe_lookup_transfer.py')
_table_namespace={}
exec(compile(_table_source.as_string() if _table_source else
             Path(__file__).with_name('probe_lookup_transfer.py').read_text(encoding='utf-8'),
             'probe_lookup_transfer.py','exec'),_table_namespace)


def reference_modules():
    """Load the frozen pure transfer helpers; never register the FRELLED viewer."""
    import sys, types
    prefix='_frelled_lookup_reference'
    if prefix not in sys.modules:
        package=types.ModuleType(prefix);package.__path__=[]
        sys.modules[prefix]=package
        _reference_modules.append(prefix)
        for name in ('transfer','shader_transfer'):
            module=types.ModuleType(prefix+'.'+name);module.__package__=prefix
            sys.modules[module.__name__]=module
            _reference_modules.append(module.__name__)
            text=bpy.data.texts['reference_'+name+'.py'].as_string()
            exec(compile(text,'reference_'+name+'.py','exec'),module.__dict__)
    return sys.modules[prefix+'.transfer'],sys.modules[prefix+'.shader_transfer']


def palette_data(scheme):
    import numpy as np
    if scheme=='GREY':return None
    image=bpy.data.images['Lookup palette '+scheme]
    return np.asarray(image.pixels[:],dtype=np.float32).reshape(256,4)


def configure_reference(group,config):
    transfer,shader_transfer=reference_modules()
    shader_transfer.configure(group,config['encoding'],config['alpha_log'],config['colour_log'])
    alpha_bounds=transfer.coordinates(config['encoding'],*config['alpha_range'])
    colour_bounds=transfer.coordinates(config['encoding'],*config['colour_range'])
    values=[*alpha_bounds,*colour_bounds,config['opacity'],config['clip'],config['contrast'],
            .5+config['brightness'],*config['tint'],float(config['affect']),
            float(config['scheme']!='GREY'),0.,80.,0.,
            *transfer.display_parameters(*config['alpha_range'],config['alpha_log']),
            *transfer.display_parameters(*config['colour_range'],config['colour_log'])]
    desired=(bpy.data.images['Lookup palette '+config['scheme']]
             if config['scheme']!='GREY' else None)
    if group.nodes['Palette'].image!=desired:
        group.nodes['Palette'].image=desired
    image=group.nodes['Display parameters 0'].image
    image.pixels.foreach_set(values);image.update()


def refresh(config):
    transfer,_=reference_modules()
    started=time.perf_counter()
    rgba=_table_namespace['table'](config,palette_data(config['scheme']),transfer.remap)
    calculated=time.perf_counter()
    image=bpy.data.images['FRELLED lookup table']
    image.pixels.foreach_set(rgba.ravel());image.update()
    assigned=time.perf_counter()
    configure_reference(bpy.data.node_groups['FRELLED production appearance'],config)
    finished=time.perf_counter()
    _updates.append(dict(config=config,calculation_ms=(calculated-started)*1000,
                         image_update_cpu_ms=(assigned-calculated)*1000,
                         reference_update_ms=(finished-assigned)*1000,
                         total_cpu_ms=(finished-started)*1000))
    if len(_updates)>200:del _updates[:-200]
    return rgba


def apply(self=None,context=None):
    global _selected_shader,_settings_signature,_error
    _error=''
    for window,area in views():
        scene=window.scene;p=scene.transparency_probe
        if scene.eevee.taa_samples!=1:scene.eevee.taa_samples=1
        if scene.render.preview_pixel_size!='1':scene.render.preview_pixel_size='1'
        config=_table_namespace['configuration'](p.preset,p.opacity)
        signature=json.dumps(config,sort_keys=True)
        if signature!=_settings_signature:
            try:
                refresh(config)
            except Exception as exc:
                _error=str(exc)
                raise
            _settings_signature=signature
        if _selected_shader!=p.mode:
            for mat in bpy.data.materials:
                if mat.get('m33_slice'):
                    nodes,links=mat.node_tree.nodes,mat.node_tree.links
                    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
                    source=nodes['Lookup appearance' if p.mode=='L' else 'Production appearance']
                    links.new(source.outputs['Shader'],output.inputs['Surface'])
            # F uses an additional spectral UV attribute. Rebuild the mesh draw
            # batches when the connected shader's attribute requirements change.
            for ob in scene.objects:
                if ob.get('probe_mode'):ob.data.update()
            window.view_layer.update()
            _selected_shader=p.mode
        for ob in scene.objects:
            if ob.get('probe_mode'):
                hidden=p.paused or ob['probe_count']!=int(p.count)
                if ob.hide_get(view_layer=window.view_layer)!=hidden:
                    ob.hide_set(hidden,view_layer=window.view_layer)
                if ob.hide_render!=hidden:ob.hide_render=hidden
        desired='SOLID' if p.paused else 'MATERIAL'
        if area.spaces.active.shading.type!=desired:area.spaces.active.shading.type=desired
        area.tag_redraw()


def draw():
    # Both methods remain in Eevee; the original ordering works for either.
    context=bpy.context
    if context.scene and context.scene.get(MARKER)==VERSION and context.region_data:
        p=context.scene.transparency_probe
        if not p.paused:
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
    _original_draw()


def snapshot(context):
    # The earlier shader snapshot does not know the new L mode.
    result=_m33_snapshot(context)
    p=context.scene.transparency_probe
    result['shader_variant']='lookup Eevee' if p.mode=='L' else 'production FRELLED graph'
    result['display_config']=_table_namespace['configuration'](p.preset,p.opacity)
    result['lookup_updates']=list(_updates)
    result['shader_source_hashes']=json.loads(context.scene['shader_source_hashes'])
    return result


class LookupProbeSettings(bpy.types.PropertyGroup):
    __annotations__=dict(ShaderProbeSettings.__annotations__)
    mode:bpy.props.EnumProperty(name='Drawing method',items=[
        ('F','F: Eevee, FRELLED shader','The production appearance graph'),
        ('L','L: Eevee, lookup shader','A complete PNG16 scalar table for the selected display settings')],default='L',update=apply)
    count:bpy.props.EnumProperty(name='Projection',items=[('80','XY (80)','80 planes'),('270','XZ (270)','270 planes'),('300','ZY (300)','300 planes')],default='80',update=apply)
    preset:bpy.props.EnumProperty(name='Display preset',items=[(key,value['label'],'Matched settings for both methods') for key,value in _table_namespace['PRESETS'].items()],default='neutral',update=apply)
    opacity:bpy.props.FloatProperty(name='Maximum opacity',default=.1,min=0,max=1,update=apply)
    paused:bpy.props.BoolProperty(name='Pause drawing',default=False,update=apply)


class LookupProbePanel(bpy.types.Panel):
    bl_label='M33 lookup comparison'
    bl_idname='PROBE_PT_m33_lookup'
    bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Probe'
    @classmethod
    def poll(cls,context):
        return context.scene.get(MARKER)==VERSION and hasattr(context.scene,'transparency_probe')
    def draw(self,context):
        layout=self.layout;p=context.scene.transparency_probe
        c=layout.column();c.enabled=_trial is None
        c.prop(p,'mode',text='')
        c.label(text='Projection (all slices)');c.row().prop(p,'count',expand=True)
        c.prop(p,'preset',text='')
        c.prop(p,'opacity');c.operator('transparency_probe.reset_view')
        layout.label(text='Pixel size 1. One Eevee sample.')
        layout.operator('transparency_probe.pause',text='Resume drawing' if p.paused else 'Pause drawing')
        row=layout.row();row.enabled=_trial is None and not p.paused and not _error
        row.operator('transparency_probe.sample')
        if _trial:layout.label(text=f"Recording {len(_trial['times'])}/8 samples...")
        elif _results and _results[-1]['median_ms'] is not None:
            layout.label(text=f"Last: {_results[-1]['median_ms']:.1f} ms (not FPS)")
        if _updates:
            u=_updates[-1]
            layout.label(text=f"Last table calculation: {u['calculation_ms']:.1f} ms")
        if _error:layout.label(text='Lookup error. Please save a report.',icon='ERROR')
        layout.label(text='Notes for the next sample');layout.prop(p,'notes',text='')
        row=layout.row();row.enabled=_trial is None;row.operator('transparency_probe.save_report')
        layout.label(text=f'Samples in memory: {len(_results)}')


ProbeSettings=LookupProbeSettings
CLASSES=(LookupProbeSettings,PROBE_OT_reset,PROBE_OT_pause,PROBE_OT_sample,PROBE_OT_save,LookupProbePanel)

if __name__=='__main__':start()
